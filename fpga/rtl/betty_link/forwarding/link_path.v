// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One direction. Rank counts upstream nodes. The two sides of a line run
// simultaneously with complementary ranks. Reset on epoch or map change.
module link_path #(parameter CHANNELS=12, HOST=0) (
    input wire clk, rst, tick,
    input wire [31:0] epoch,
    input wire [63:0] sample,
    input wire [15:0] generation,
    input wire [2:0] units, rank, slot_id,
    input wire [CHANNELS-1:0] local_present,
    input wire [24*CHANNELS-1:0] local_pcm,
    input wire rx_valid,rx_first,rx_last,
    input wire [7:0] rx_data,
    output wire tx_valid,tx_first,tx_last,
    output wire [7:0] tx_data,
    output reg aligned,
    output reg [6*CHANNELS-1:0] present,
    output reg [144*CHANNELS-1:0] pcm,
    output reg [31:0] missing,errors,
    input wire [6*CHANNELS-1:0] host_mask,
    input wire [144*CHANNELS-1:0] host_pcm
);
    localparam N=6*CHANNELS;
    localparam C=CHANNELS;
    reg [25*C-1:0] delay [0:7];
    reg [25*N-1:0] history [0:7];
    reg [2:0] age;
    reg launch,received;
    reg [63:0] outgoing;
    reg [N-1:0] tx_present;
    reg [24*N-1:0] tx_pcm;
    wire accepted, rejected, overrun;
    wire [N-1:0] incoming;
    wire [24*N-1:0] in_pcm;
    wire [63:0] tag=sample-rank;
    wire [2:0] lag=units-1'b1;
    wire [2:0] read_at=sample[2:0]-lag;
    wire [25*C-1:0] past;
    wire [25*C-1:0] delayed=rank==0 ? {local_present,local_pcm} : past;
    wire [N-1:0] combined;
    wire [24*N-1:0] combined_pcm;
    wire available=received && rank!=0;
    // Master injects computer returns only into slots reserved for DACs.
    // Preserve sample alignment when the master lies inside the chain.
    wire [25*N-1:0] returns;
    generate if(HOST) begin: injection
        reg [25*N-1:0] queue [0:7];
        // In the integrated profile sample and rank are stable for two
        // clocks before dispatch. Prefetch only historical entries. Rank
        // zero must see the current local and host words on dispatch.
        reg [2:0] index;
        reg [25*N-1:0] previous_host;
        reg [25*C-1:0] previous_local;
        always @(posedge clk) begin
            index<=tag[2:0];
            previous_local<=delay[index];
            previous_host<=queue[index];
            if(tick && !rst) queue[sample[2:0]]<={host_mask,host_pcm};
        end
        assign past=previous_local;
        assign returns=rank==0 ? {host_mask,host_pcm} : previous_host;
    end else begin: no_injection
        assign past=delay[tag[2:0]];
        assign returns=0;
    end endgenerate
    genvar i;
    generate
        for(i=0;i<N;i=i+1) begin: slot
            wire own=slot_id==i/C;
            wire adc=own && delayed[24*C+i%C];
            wire inject=returns[24*N+i];
            assign combined[i]=age>=rank && (adc || inject || (available && incoming[i]));
            assign combined_pcm[24*i+:24]=combined[i] ?
                (adc ? delayed[24*(i%C)+:24] : inject ? returns[24*i+:24] : in_pcm[24*i+:24]) : 0;
        end
    endgenerate
    link_rx #(N) receiver(clk,rst,tick,epoch,tag+64'd1,generation,
        rx_valid,rx_first,rx_last,rx_data,accepted,rejected,incoming,in_pcm);
    link_tx #(N) sender(clk,rst,launch,epoch,outgoing,generation,
        tx_present,tx_pcm,tx_valid,tx_first,tx_last,tx_data,overrun);
    always @(posedge clk) begin
        if(tick && !rst) delay[sample[2:0]]<={local_present,local_pcm};
        // Use the registered outgoing record. A history entry is first
        // eligible at a later sample. Same-sample delivery bypasses RAM.
        if(launch && !rst) history[outgoing[2:0]]<={tx_present,tx_pcm};
        if(rst) begin
            launch<=0; received<=0; age<=0;
            aligned<=0; present<=0; pcm<=0;
            missing<=0; errors<=0;
        end else begin
            launch<=tick;
            aligned<=tick && age>=lag;
            if(rejected || overrun) errors<=errors+1'b1;
            if(accepted) received<=1;
            if(tick) begin
                if(rank!=0 && !received && age>=rank) missing<=missing+1'b1;
                if(age<6) age<=age+1'b1;
                received<=0;
                outgoing<=tag;
                tx_present<=combined;
                tx_pcm<=combined_pcm;
                if(age<lag) begin
                    present<=0; pcm<=0;
                end else if(rank==lag) {present,pcm}<={combined,combined_pcm};
                else {present,pcm}<=history[read_at];
            end
        end
    end
endmodule

// Integrated PCM72 path. At dispatch (sample clock +3) snapshot the masks,
// local words and addresses. Stream slots 0..71 one per clock. Both sides
// finish before the next sample even at the 651-clock minimum period.
module link_stream (
    input wire clk,rst,tick,
    input wire [31:0] epoch,
    input wire [63:0] sample,
    input wire [15:0] generation,
    input wire [2:0] units,rank,slot_id,
    input wire [11:0] local_present,
    input wire [287:0] local_pcm,
    input wire rx_valid,rx_first,rx_last,
    input wire [7:0] rx_data,
    output wire tx_valid,tx_first,tx_last,
    output wire [7:0] tx_data,
    output reg aligned,
    output reg [71:0] present,
    output reg [23:0] pcm,
    output reg [31:0] missing,errors,
    input wire [71:0] host_mask,
    input wire [23:0] host_word
);
    reg [299:0] local_delay [0:7];
    reg [71:0] host_valid [0:7];
    reg [71:0] history_valid [0:7];
    reg [23:0] hosts [0:1023];
    reg [23:0] history [0:1023];
    reg [2:0] age,source_row,write_row,read_row;
    reg [63:0] outgoing;
    reg received,launch,immediate,bypass,mature;
    reg [6:0] slot;
    wire [63:0] tag=sample-rank;
    wire [2:0] lag=units-1'b1;
    wire [2:0] read_at=sample[2:0]-lag;
    wire [299:0] source=rank==0 ? {local_present,local_pcm} : local_delay[tag[2:0]];
    wire [71:0] inject=rank==0 ? host_mask : host_valid[tag[2:0]];
    wire accepted,rejected,overrun;
    wire [71:0] incoming;
    wire [23:0] rx_word;
    wire [71:0] adc;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: bank
        assign adc[12*i+:12]=slot_id==i ? source[299:288] : 12'd0;
    end endgenerate
    wire [71:0] combined=age>=rank ?
        (adc | inject | ((received && rank!=0) ? incoming : 72'd0)) : 72'd0;
    reg [71:0] tx_mask,adc_slots,host_slots,valid_slots;
    reg [287:0] local_words;
    reg [23:0] local_q,host_q,previous_host,previous_pcm;
    reg adc_q,inject_q,valid_q;
    reg [23:0] merged,aligned_q,pipe1,pipe2;
    reg [6:0] slot_q,slot_qq;
    reg run_q,run_qq;
    link_stream_rx receiver(clk,rst,tick,epoch,tag+64'd1,generation,
        rx_valid,rx_first,rx_last,rx_data,accepted,rejected,incoming,slot,rx_word);
    link_tx #(72,1) sender(clk,rst,launch,epoch,outgoing,generation,
        tx_mask,{1704'd0,merged},tx_valid,tx_first,tx_last,tx_data,overrun);
    wire [23:0] selected=!valid_q ? 24'd0 : adc_q ? local_q :
        inject_q ? (immediate ? host_q : previous_host) : rx_word;

    // A reset invalidates the masks. Preserve an in-flight sample for a
    // consumer that already took its snapshot before the reset edge.
    always @(posedge clk) begin
        if(tick) begin
            slot<=0;
            source_row<=sample[2:0]; write_row<=tag[2:0]; read_row<=read_at;
            immediate<=rank==0; bypass<=rank==lag; mature<=age>=lag && !rst;
            adc_slots<=adc; host_slots<=inject; valid_slots<=combined;
            local_words<=source[287:0];
        end else if(slot<72) begin
            slot<=slot+1'b1;
            adc_slots<=adc_slots>>1; host_slots<=host_slots>>1;
            valid_slots<=valid_slots>>1;
            local_words<={local_words[23:0],local_words[287:24]};
            hosts[{source_row,slot}]<=host_word;
        end
        // Dispatch +1 reads the three memories in parallel.
        local_q<=local_words[23:0]; host_q<=host_word;
        adc_q<=adc_slots[0]; inject_q<=host_slots[0]; valid_q<=valid_slots[0];
        previous_host<=hosts[{write_row,slot}];
        previous_pcm<=history[{read_row,slot}];
        slot_q<=slot; run_q<=slot<72;
        // Dispatch +2 selects the forwarded and locally aligned samples.
        slot_qq<=slot_q; run_qq<=run_q;
        merged<=selected;
        aligned_q<=!mature ? 24'd0 : bypass ? selected : previous_pcm;
        if(run_qq) history[{write_row,slot_qq}]<=merged;
        // First output is stable before the sample's clock +9.
        pipe1<=aligned_q; pipe2<=pipe1; pcm<=pipe2;
    end
    always @(posedge clk) begin
        if(rst) begin
            launch<=0; received<=0; age<=0; aligned<=0; present<=0;
            missing<=0; errors<=0;
        end else begin
            launch<=tick; aligned<=tick && age>=lag;
            if(rejected || overrun) errors<=errors+1'b1;
            if(accepted) received<=1;
            if(tick) begin
                if(rank!=0 && !received && age>=rank) missing<=missing+1'b1;
                if(age<6) age<=age+1'b1;
                received<=0; outgoing<=tag; tx_mask<=combined;
                host_valid[sample[2:0]]<=host_mask;
                local_delay[sample[2:0]]<={local_present,local_pcm};
                history_valid[tag[2:0]]<=combined;
                present<=age<lag ? 72'd0 : rank==lag ? combined : history_valid[read_at];
            end
        end
    end
endmodule
