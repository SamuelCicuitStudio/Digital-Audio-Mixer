// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Gigabit only. Supply a buffered, phase-aligned PHY clock. The supervisor
// must assert clear on loss of link, speed change or management reset.
module rgmii_rx(
    input wire rx_clk, capture_clk, core_clk, clear, delay_ready,
    input wire [3:0] rxd,
    input wire rx_ctl,
    output reg valid,
    output reg [7:0] data,
    output reg dropped_rx
);
    wire rx_rst,core_rst;
    reset_release release_rx(rx_clk,clear || !delay_ready,rx_rst);
    reset_release release_core(core_clk,clear,core_rst);
    wire [4:0] pads={rx_ctl,rxd};
`ifdef SYNTHESIS
    wire [4:0] rising,falling,delayed_pads;
    genvar i;
    generate for(i=0;i<5;i=i+1) begin: input_ddr
        (* IODELAY_GROUP="C1_NET_RX" *)
        IDELAYE2 #(.CINVCTRL_SEL("FALSE"),.DELAY_SRC("IDATAIN"),
            .HIGH_PERFORMANCE_MODE("TRUE"),.IDELAY_TYPE("FIXED"),
            .IDELAY_VALUE(16),.PIPE_SEL("FALSE"),
            .REFCLK_FREQUENCY(200.0),.SIGNAL_PATTERN("DATA")) align_data(
            .C(1'b0),.CE(1'b0),.CINVCTRL(1'b0),.CNTVALUEIN(5'b0),
            .DATAIN(1'b0),.IDATAIN(pads[i]),.INC(1'b0),.LD(1'b0),
            .LDPIPEEN(1'b0),.REGRST(1'b0),.DATAOUT(delayed_pads[i]),
            .CNTVALUEOUT());
        IDDR #(.DDR_CLK_EDGE("SAME_EDGE_PIPELINED"),.SRTYPE("ASYNC")) capture(
            .C(capture_clk),.CE(1'b1),.D(delayed_pads[i]),.R(rx_rst),.S(1'b0),
            .Q1(rising[i]),.Q2(falling[i]));
    end endgenerate
`else
    reg [4:0] low,high,rising,falling;
    always @(negedge capture_clk or posedge rx_rst)
        if(rx_rst) high<=0; else high<=pads;
    always @(posedge capture_clk or posedge rx_rst)
        if(rx_rst) begin low<=0; rising<=0; falling<=0; end
        else begin low<=pads; rising<=low; falling<=high; end
`endif
    // The falling control bit encodes DV xor ER. Ignore the idle status
    // nibbles. Require a real idle after the IDDR pipeline fills on reset.
    wire dv=rising[4];
    wire error=dv ^ falling[4];
    reg [1:0] primed;
    reg armed,inside_frame,bad;
    reg [10:0] length;
    reg [1:0] bank;
    wire full,empty;
    wire [12:0] descriptor;
    wire commit=inside_frame && !dv && !bad && !full && length>=72;
    // The synchronized FIFO empty flag qualifies the bundled data. Capture
    // once in the core domain before using it for BRAM addressing or pop.
    reg [12:0] current;
    reg loaded;
    wire [10:0] size=current[10:0];
    reg [10:0] offset;
    reg [3:0] gap;
    wire reading=loaded && gap==0 && !core_rst;
    wire finish=reading && offset==size-1'b1;
    // Only a completed frame crosses the domain boundary. Hold the FIFO
    // head until the last byte has been read so the bank cannot be reused.
    frame_fifo #(.WIDTH(13),.AW(2),.SHARED_RESET(1)) descriptors(
        .wclk(rx_clk),.rclk(core_clk),.clear({rx_rst,core_rst}),
        .push(commit),.pop(finish),.din({bank,length}),.head(descriptor),
        .full(full),.empty(empty),.overflow(),.underflow(),.used_w(),.used_r());
    (* ram_style="block" *) reg [7:0] bytes[0:8191];
    always @(posedge rx_clk)
        if(!rx_rst && armed && dv && !full && !bad && length<1526)
            bytes[{bank,length}]<={falling[3:0],rising[3:0]};
    // Reset the write address counters synchronously in the PHY domain.
    // release_rx holds reset through the first clocks after a stopped PHY.
    always @(posedge rx_clk) begin
        if(rx_rst) begin
            armed<=0; primed<=0; inside_frame<=0; length<=0;
            bank<=0; bad<=0; dropped_rx<=0;
        end else begin
            primed<={primed[0],1'b1};
            dropped_rx<=0;
            if(!dv) begin
                if(primed[1] && !error) armed<=1;
                if(commit) bank<=bank+1'b1;
                dropped_rx<=inside_frame && !commit;
                inside_frame<=0; bad<=0; length<=0;
            end else if(armed) begin
                inside_frame<=1;
                bad<=bad || error || full || length>=1526;
                if(length<1526) length<=length+1'b1;
            end
        end
    end
    // Synchronous read, one uninterrupted byte per core clock. mac_rx
    // receives preamble and FCS and remains responsible for CRC validation.
    always @(posedge core_clk)
        if(reading) data<=bytes[{current[12:11],offset}];
    always @(posedge core_clk or posedge core_rst)
        if(core_rst) valid<=0;
        else valid<=reading;
    always @(posedge core_clk) begin
        if(core_rst) begin offset<=0; loaded<=0; gap<=0; end
        else begin
            if(!loaded && !empty) begin
                current<=descriptor;
                loaded<=1;
            end else if(finish) loaded<=0;
            if(gap!=0) gap<=gap-1'b1;
            if(finish) begin offset<=0; gap<=12; end
            else if(reading) offset<=offset+1'b1;
        end
    end
endmodule
