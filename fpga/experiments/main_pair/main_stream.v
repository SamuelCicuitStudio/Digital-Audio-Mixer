// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Trial for 72-slot records only. Wrap the unmodified link_tx and link_rx.
// The original receiver remains the sole authority for frame acceptance.
module main_stream #(parameter INSERT=0) (
    input wire clk, rst, tick,
    input wire [10:0] stream,
    input wire [575:0] send_field,
    output wire [10:0] translated,
    output reg [575:0] field
);
    wire valid=stream[10], first=stream[9];
    reg [8:0] index;
    reg [31:0] difference;
    wire [31:0] next;
    wire [8:0] offset=first ? 9'd0 : index;
    wire pad=offset>=36 && offset<=320 && offset[1:0]==0;
    wire [7:0] extra=INSERT ? field[575:568] : stream[7:0];
    // CRC(a) XOR CRC(b) = CRC0(a XOR b) for equal-length messages,
    // with no final complement on CRC0. Preserve any incoming syndrome.
    wire [7:0] delta=offset>=321 ? difference[31:24] :
                     pad ? extra : offset==2 ? 8'h03 : 8'd0;
    assign translated={stream[10:8],stream[7:0]^delta};
    crc32_byte fold(first ? 32'd0 : difference,delta,next);
    always @(posedge clk) begin
        if(tick) index<=0;
        else if(valid) begin
            index<=offset+1'b1;
            difference<=offset<321 ? next : difference<<8;
            if(INSERT && first) field<=rst ? 576'd0 : send_field;
            else if(pad) field<={field[567:0],stream[7:0]};
        end
    end
endmodule

// One direction. Positions (not raw slot IDs) identify the six partials.
// raw_accept is the existing link_path receiver's one-clock acceptance.
module main_hop #(parameter WEST=0) (
    input wire clk,rst,tick,
    input wire [2:0] units,position,owner,age,
    input wire [15:0] scene,
    input wire [2:0] counter,
    input wire [90:0] contribution,
    input wire [10:0] incoming,raw_tx,
    input wire raw_accept,
    output wire [10:0] raw_rx,outgoing,
    output wire [540:0] aligned
);
    wire [575:0] received;
    reg [575:0] send_field;
    main_stream #(0) decode(clk,rst,tick,incoming,576'd0,raw_rx,received);
    main_stream #(1) encode(clk,rst,tick,raw_tx,send_field,outgoing,);
    wire [2:0] lag=units-1'b1;
    wire [2:0] rank=WEST ? lag-position : position;
    wire [5:0] own=6'd1<<position;
    wire [5:0] before_mask,invalid;
    wire [539:0] combined;
    reg [539:0] upstream;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: slot
        wire signed [44:0] l=received[539-i*90-:45];
        wire signed [44:0] r=received[494-i*90-:45];
        localparam signed [44:0] MAXIMUM=45'sd12<<<40;
        if(i==0) assign before_mask[i]=!WEST && position!=0;
        else assign before_mask[i]=WEST ? (i>position && i<units) : i<position;
        assign invalid[i]=before_mask[i] ?
            (l>MAXIMUM || l< -MAXIMUM || r>MAXIMUM || r< -MAXIMUM) : |{l,r};
        assign combined[539-i*90-:90]=own[i] ? contribution[89:0] :
                                         before_mask[i] ? upstream[539-i*90-:90] : 0;
    end endgenerate
    reg qualified;
    wire match=received[575:540]=={5'd0,owner,scene,6'd0,before_mask};
    wire complete=age>rank && contribution[90] && (rank==0 || qualified);
    wire [540:0] current={complete,combined};
    reg [540:0] history [0:7];
    wire [2:0] address=counter-rank;
    wire [2:0] delayed=counter-lag;
    assign aligned=rank==lag ? current : history[delayed];
    always @(posedge clk) begin
        if(rst || tick) qualified<=0;
        else if(raw_accept) begin
            qualified<=match && !(|invalid);
            upstream<=received[539:0];
        end
        if(tick && !rst) begin
            history[address]<=current;
            // An incomplete branch transports the original raw record
            // with an empty contribution set. Never advertise a partial PA mix.
            send_field<={5'd0,owner,scene,6'd0,
                         complete ? {before_mask | own,combined} : 546'd0};
        end
    end
endmodule
