// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Accept at edge n. Return valid and the corresponding sample at n+1.
module sample_gain #(
    parameter WIDTH=24, GAIN_BITS=18, FRACTION=15
) (
    input wire clk, rst, valid, bypass,
    input wire signed [WIDTH-1:0] sample,
    input wire signed [GAIN_BITS-1:0] gain,
    output reg out_valid,
    output reg signed [WIDTH-1:0] out_sample,
    output reg clipped
);
    localparam PRODUCT_BITS = WIDTH + GAIN_BITS;
    reg signed [PRODUCT_BITS-1:0] product;
    reg signed [WIDTH-1:0] dry;
    reg pending, dry_path;
    wire signed [WIDTH-1:0] wet;
    wire overflow;
    round_sat #(PRODUCT_BITS,FRACTION,WIDTH) quantize(product,wet,overflow);
    always @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            out_valid <= 0;
            out_sample <= 0;
            clipped <= 0;
        end else begin
            pending <= valid;
            out_valid <= pending;
            if (valid) begin
                product <= sample * gain;
                dry <= sample;
                dry_path <= bypass;
            end
            clipped <= pending && !dry_path && overflow;
            if (pending) out_sample <= dry_path ? dry : wet;
        end
    end
endmodule
