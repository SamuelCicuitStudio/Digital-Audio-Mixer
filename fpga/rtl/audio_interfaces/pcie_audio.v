// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// User BAR. One outstanding transfer per direction. AW and W may arrive
// in either order. The only writable register is the session acknowledgement.
module betty_host_bar(
    input wire clk,reset_n,
    input wire [31:0] awaddr,wdata,araddr,
    input wire [3:0] wstrb,
    input wire awvalid,wvalid,bready,arvalid,rready,
    output wire awready,wready,arready,
    output reg bvalid,rvalid,
    output reg [1:0] bresp,rresp,
    output reg [31:0] rdata,
    input wire [31:0] token,state,received,sent,
    output reg write,
    output reg [31:0] value
);
    reg address_seen,data_seen,address_ok,mask_ok;
    assign awready=reset_n && !address_seen && !bvalid;
    assign wready=reset_n && !data_seen && !bvalid;
    assign arready=reset_n && !rvalid;
    always @(posedge clk) begin
        write<=0;
        if(!reset_n) begin
            address_seen<=0; data_seen<=0; bvalid<=0; rvalid<=0;
            bresp<=0; rresp<=0; rdata<=0; value<=0;
        end else begin
            if(bvalid && bready) bvalid<=0;
            if(rvalid && rready) rvalid<=0;
            if(awready && awvalid) begin
                address_seen<=1;
                address_ok<=awaddr==32'h14;
            end
            if(wready && wvalid) begin
                data_seen<=1;
                value<=wdata;
                mask_ok<=&wstrb;
            end
            if(address_seen && data_seen) begin
                address_seen<=0; data_seen<=0;
                write<=address_ok && mask_ok;
                bvalid<=1;
                bresp<=address_ok && mask_ok ? 2'b00 : 2'b10;
            end
            if(arready && arvalid) begin
                rvalid<=1; rresp<=0;
                case(araddr)
                    0: rdata<=32'h42545901; // BTY, version 1
                    4: rdata<=token;
                    8: rdata<=state;
                    12: rdata<=received;
                    16: rdata<=sent;
                    default: begin rdata<=0; rresp<=2; end
                endcase
            end
        end
    end
endmodule

// One packet per 32 frames. Each 64-byte frame carries session and sequence,
// six pairs of left-aligned signed 24-bit samples and a trailer.
// A stopped PCIe clock cannot stop the mixer or extend its supervisor lease.
module betty_pcie_audio #(
    parameter SUP_CLOCKS=1250000, HOST_CLOCKS=2500000, PERIOD=32, AW=7
)(
    input wire clk,rst,tick,rate96,allowed,command,
    input wire [31:0] control,
    input wire [287:0] capture,
    output reg [287:0] playback,
    output reg valid,active,
    output wire [31:0] status,
    input wire pclk,reset_n,operational,write,
    input wire [31:0] value,
    output wire [31:0] token,state,
    output reg [31:0] received,sent,
    input wire [63:0] hdata,
    input wire [7:0] hkeep,
    input wire hvalid,hlast,
    output wire hready,
    output reg [63:0] cdata,
    output reg cvalid,clast,
    input wire cready
);
    // A four-phase offer interlock prevents reusing a stale PCIe acknowledge.
    // Only the stable held token crosses as a bundle, before offer reaches
    // its third synchronizer. Read the echoed token from the host BAR.
    reg [15:0] session;
    reg offer,armed,committed,failed;
    reg [23:0] lease;
    reg [31:0] sample_index;
    reg [4:0] warm;
    wire [31:0] expected={8'hb1,7'd0,rate96,session};
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [31:0] key0,key1;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [2:0] offers;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] owners;
    wire link=reset_n && operational;
    always @(posedge pclk) begin
        key0<=expected; key1<=key0;
        offers<=!link ? 0 : {offers[1:0],offer};
        owners<=!link ? 0 : {owners[0],active};
    end
    reg draining;
    wire offered=offers[2] && link && !draining;
    assign token=offered ? key1 : 0;
    reg [23:0] timeout_count;
    reg invalid;
    wire heartbeat=offered && write && value==token;
    wire driver=offered && !invalid && timeout_count!=0;
    wire [AW:0] play_fill;
    wire play_full,play_empty,rec_full,rec_empty;
    wire [287:0] play_head;
    wire [319:0] rec_head;
    // Reset both ends together. Each clock domain releases locally.
    // An endpoint reset must flush both ends even if pclk stops. Release
    // it on clk before sampling the two synchronous mixer conditions.
    // Only the registered flush drives the asynchronous presets. Never
    // combine reset sources in a LUT on an asynchronous reset tree.
    wire c_link,creset,preset;
    reset_release c_endpoint(clk,!reset_n,c_link);
    (* KEEP="TRUE" *) reg flush;
    always @(posedge clk or posedge c_link)
        if(c_link) flush<=1;
        else flush<=rst || !offer;
    reset_release cc(clk,flush,creset);
    reset_release pc(pclk,flush,preset);
    // Independent proof of clock progress. A frozen high driver report
    // must expire even if the endpoint clock disappears with the cable.
    reg [9:0] alive;
    always @(posedge pclk)
        if(!reset_n) alive<=0;
        else alive<=alive+1'b1;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [4:0] report0,report1;
    // Cross only registered levels. Timeout reduction and link qualification
    // must settle on pclk before their first synchronizer stage.
    (* KEEP="TRUE" *) reg [2:0] link_report;
    always @(posedge pclk)
        link_report<=reset_n ? {driver,offered,link} : 3'b000;
    reg last_alive;
    reg [11:0] silence;
    always @(posedge clk) begin
        report0<={alive[9],invalid,link_report}; report1<=report0;
        last_alive<=report1[4];
        if(rst) silence<=4095;
        else if(last_alive!=report1[4]) silence<=0;
        else if(!(&silence)) silence<=silence+1'b1;
    end
    wire healthy=report1[0] && !(&silence);
    wire echo=report1[1];
    wire host=report1[2];
    wire bad=report1[3];
    wire prepared=offer && echo && host && !bad && !creset && play_fill>=PERIOD;
    wire begin_cmd=control[31:16]==16'hb701 && control[15:0]!=0 &&
                   control[15:0]!=session;
    wire refresh=control[15:0]==session && (control[31:16]==16'hb701 ||
                   control[31:16]==16'hb703);
    wire stop=command && !refresh;
    wire abort=c_link || !healthy || !allowed || stop || !lease ||
               (armed && (!echo || !host)) || (echo && bad);
    wire take=tick && active && !abort && !play_empty && !rec_full;
    assign status={session,8'd0,failed,active,committed,prepared,host,echo,offer,healthy};
    always @(posedge clk) begin
        valid<=0;
        if(rst) begin
            offer<=0; session<=0; lease<=0; armed<=0; failed<=0;
            active<=0; committed<=0; playback<=0; sample_index<=0; warm<=0;
        end else begin
            if(tick) sample_index<=sample_index+1'b1;
            // valid and active fall on revoke. Scrub the data register on
            // the following edge without loading the permission path.
            if(!offer) begin
                playback<=0;
                if(command && begin_cmd && allowed && healthy && !c_link && !echo && !host && !bad) begin
                    offer<=1; session<=control[15:0]; lease<=SUP_CLOCKS; failed<=0;
                end
            end else if(abort || (tick && active && (play_empty || rec_full))) begin
                failed<=!(command && control==0);
                offer<=0; armed<=0; committed<=0; active<=0; warm<=0;
            end else begin
                lease<=command && refresh ? SUP_CLOCKS : lease-1'b1;
                if(echo && host) armed<=1;
                if(command && control[31:16]==16'hb703 && prepared) committed<=1;
                if(tick && committed && prepared) active<=1;
                if(take) begin
                    valid<=1; playback<=play_head;
                    if(warm!=16) warm<=warm+1'b1;
                end
            end
        end
    end

    reg [2:0] rx_beat,tx_beat;
    reg [7:0] rx_period,tx_period;
    reg [287:0] assembling;
    wire in_end=rx_beat==7;
    wire out_end=tx_beat==7;
    wire packet_end=in_end && rx_period==PERIOD-1;
    assign hready=driver && !preset && !play_full;
    wire transfer=hvalid && hready;
    // Only the six PCM beats have two reserved low bytes. Reject a format
    // mismatch before the offending frame can enter the playback FIFO.
    wire bad_padding=rx_beat!=0 && !in_end && (|{hdata[39:32],hdata[7:0]});
    wire malformed=hkeep!=8'hff || hlast!=packet_end ||
                   (rx_beat==0 && hdata!={received,token}) ||
                   (in_end && hdata!=0) || bad_padding;
    wire enqueue=transfer && in_end && !malformed;
    always @(posedge pclk) begin
        if(preset || !offered) begin
            invalid<=0; timeout_count<=0;
            received<=0; rx_period<=0; rx_beat<=0;
        end else begin
            if(heartbeat) timeout_count<=HOST_CLOCKS;
            else if(timeout_count!=0) timeout_count<=timeout_count-1'b1;
            if((write && !heartbeat) || (timeout_count==1 && !heartbeat) ||
               (transfer && malformed)) invalid<=1;
            if(transfer) begin
                rx_beat<=rx_beat+1'b1;
                if(rx_beat!=0 && !in_end)
                    assembling<={hdata[63:40],hdata[31:8],assembling[287:48]};
                if(enqueue) begin
                    received<=received+1'b1;
                    rx_period<=packet_end ? 0 : rx_period+1'b1;
                end
            end
        end
    end
    frame_fifo #(288,AW,1) from_pc(.wclk(pclk),.rclk(clk),.clear({preset,creset}),
        .push(enqueue),.pop(take),.din(assembling),.head(play_head),
        .full(play_full),.empty(play_empty),.used_r(play_fill));
    // Suppress capture from the old ADC FIFO through the first 16 ticks.
    wire present=driver && !preset && !rec_empty && (!cvalid || cready);
    frame_fifo #(320,AW,1) to_pc(.wclk(clk),.rclk(pclk),.clear({creset,preset}),
        .push(take),.pop(present && out_end),.din({sample_index,warm==16 ? capture : 288'd0}),
        .head(rec_head),.full(rec_full),.empty(rec_empty));
    wire [287:0] pcm=rec_head[287:0];
    wire [47:0] pair=pcm[48*(tx_beat-1'b1)+:48];
    // An AXI word already presented belongs to the old transfer. Hold
    // it through backpressure even on revoke. Driver must drain/cancel
    // that transfer before opening a new session, or reset the endpoint.
    always @(posedge pclk) begin
        if(!reset_n) begin
            cvalid<=0; clast<=0; cdata<=0; draining<=0;
        end else if(cvalid && !cready) begin
            if(preset || !driver) draining<=1;
        end else begin
            draining<=0; cvalid<=present;
            if(present) begin
                cdata<=tx_beat==0 ? {sent,token} : out_end ? {32'd0,rec_head[319:288]} :
                       {pair[47:24],8'd0,pair[23:0],8'd0};
                clast<=out_end && tx_period==PERIOD-1;
            end
        end
    end
    always @(posedge pclk) begin
        if(preset || !offered) begin
            sent<=0; tx_period<=0; tx_beat<=0;
        end else if(present) begin
            tx_beat<=tx_beat+1'b1;
            if(out_end) begin
                sent<=sent+1'b1;
                tx_period<=tx_period==PERIOD-1 ? 0 : tx_period+1'b1;
            end
        end
    end
    assign state={26'd0,draining,owners[1],invalid,driver,offered,link};
endmodule
