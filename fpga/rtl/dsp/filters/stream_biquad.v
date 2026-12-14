// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Direct form I. From low word to high word: b0, b1, b2, -a1, -a2.
// Coefficients must already be normalized, quantized and checked for stability.
module stream_biquad (
    input wire clk, rst, valid, bypass,
    output wire ready,
    input wire signed [31:0] sample,
    input wire [159:0] coeffs,
    output wire out_valid,
    output wire signed [31:0] result,
    output wire clipped
);
    reg signed [31:0] x1, x2, y2;
    reg skip;
    wire signed [31:0] wet;
    wire overflow;
    filter_dot #(5,1) dot(clk,rst,valid,ready,{y2,wet,x2,x1,sample},coeffs,
                         out_valid,wet,overflow);
    always @(posedge clk) begin
        if (rst) begin
            x1 <= 0;
            x2 <= 0;
            y2 <= 0;
            skip <= 0;
        end else if (valid && ready) begin
            x1 <= sample;
            x2 <= x1;
            y2 <= wet;
            skip <= bypass;
        end
    end
    assign result = skip ? x1 : wet;
    assign clipped = overflow && !skip;
endmodule
