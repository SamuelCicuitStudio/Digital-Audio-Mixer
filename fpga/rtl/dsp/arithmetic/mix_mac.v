// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Saturate after every accepted product. ACC >= WIDTH + GAIN_BITS.
module mix_mac #(
    parameter WIDTH=24, GAIN_BITS=18, ACC=48
) (
    input wire clk, rst, valid, first,
    input wire signed [WIDTH-1:0] sample,
    input wire signed [GAIN_BITS-1:0] gain,
    output reg signed [ACC-1:0] total,
    output reg clipped
);
    localparam P = WIDTH + GAIN_BITS;
    reg signed [P-1:0] product;
    reg pending, restart;
    wire signed [ACC:0] term = {{(ACC+1-P){product[P-1]}},product};
    wire signed [ACC:0] base = restart ? 0 : {total[ACC-1],total};
    wire signed [ACC:0] sum = base + term;
    wire overflow = sum[ACC] ^ sum[ACC-1];
    always @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            total <= 0;
            clipped <= 0;
        end else begin
            pending <= valid;
            if (valid) begin
                product <= sample * gain;
                restart <= first;
            end
            clipped <= pending && overflow;
            if (pending)
                total <= overflow ? {sum[ACC],{(ACC-1){~sum[ACC]}}} : sum[ACC-1:0];
        end
    end
endmodule
