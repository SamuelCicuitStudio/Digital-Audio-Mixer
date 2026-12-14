// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One direction. Rank counts upstream nodes. The two sides of a line run
// simultaneously with complementary ranks. Reset on epoch or map change.
module link_path #(parameter CHANNELS=12) (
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
    output reg [31:0] missing,errors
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
    wire [25*C-1:0] delayed=rank==0 ? {local_present,local_pcm} : delay[tag[2:0]];
    wire [N-1:0] combined;
    wire [24*N-1:0] combined_pcm;
    wire available=received && rank!=0;
    genvar i;
    generate
        for(i=0;i<N;i=i+1) begin: slot
            wire own=slot_id==i/C;
            assign combined[i]=age>=rank && (own ? delayed[24*C+i%C] : available && incoming[i]);
            assign combined_pcm[24*i+:24]=combined[i] ?
                (own ? delayed[24*(i%C)+:24] : in_pcm[24*i+:24]) : 0;
        end
    endgenerate
    link_rx #(N) receiver(clk,rst,tick,epoch,tag+64'd1,generation,
        rx_valid,rx_first,rx_last,rx_data,accepted,rejected,incoming,in_pcm);
    link_tx #(N) sender(clk,rst,launch,epoch,outgoing,generation,
        tx_present,tx_pcm,tx_valid,tx_first,tx_last,tx_data,overrun);
    always @(posedge clk) begin
        if(tick && !rst) begin
            delay[sample[2:0]]<={local_present,local_pcm};
            history[tag[2:0]]<={combined,combined_pcm};
        end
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
