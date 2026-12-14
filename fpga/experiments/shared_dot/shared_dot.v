// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Isolated arithmetic cost probe. One product per valid clock, up to
// 1024 terms per dot product. The scheduler supplies samples and weights.
module shared_dot (
    input wire clk, rst, valid, first, last,
    input wire signed [31:0] x, coefficient,
    output reg out_valid, clipped,
    output reg signed [31:0] result
);
    reg signed [31:0] sample,k;
    reg start,issue;
    reg [2:0] tail;
    wire signed [73:0] sum;
    wire saturated,overflow;
    wire signed [31:0] rounded;
    mix_mac #(32,32,74) engine(clk,rst,issue,start,sample,k,sum,overflow);
    round_sat #(74,29,32) quantize(sum,rounded,saturated);
    always @(posedge clk) begin
        if(rst) begin
            issue<=0;
            tail<=0;
            out_valid<=0;
            clipped<=0;
            result<=0;
        end else begin
            sample<=x;
            k<=coefficient;
            start<=first;
            issue<=valid;
            tail<={tail[1:0],valid && last};
            out_valid<=tail[2];
            clipped<=tail[2] && (overflow || saturated);
            if(tail[2]) result<=rounded;
        end
    end
endmodule
