// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// TAPS >= 2. Coefficient 0 multiplies the current sample. Bypass keeps state hot.
module stream_fir #(parameter TAPS=8) (
    input wire clk, rst, valid, bypass,
    output wire ready,
    input wire signed [31:0] sample,
    input wire [32*TAPS-1:0] coeffs,
    output wire out_valid,
    output wire signed [31:0] result,
    output wire clipped
);
    reg [32*(TAPS-1)-1:0] history;
    reg [31:0] dry;
    reg skip;
    wire signed [31:0] wet;
    wire overflow;
    wire [32*TAPS-1:0] taps = {history,sample};
    filter_dot #(TAPS,0) dot(clk,rst,valid,ready,taps,coeffs,out_valid,wet,overflow);
    always @(posedge clk) begin
        if (rst) begin
            history <= 0;
            skip <= 0;
        end else if (valid && ready) begin
            history <= taps[32*(TAPS-1)-1:0];
            dry <= sample;
            skip <= bypass;
        end
    end
    assign result = skip ? dry : wet;
    assign clipped = overflow && !skip;
endmodule
