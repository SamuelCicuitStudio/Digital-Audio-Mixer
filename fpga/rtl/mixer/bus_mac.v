// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// RAM and presence lookup are registered before the multiplier. Up to 1023
// products per bus, each with 42 fractional bits. Only round once per bus.
module bus_mac (
    input wire clk, rst, valid, last, missing, degraded,
    input wire signed [31:0] sample,
    input wire signed [17:0] gain,
    output reg emit, partial, clip,
    output reg signed [31:0] result
);
    reg signed [31:0] x;
    reg signed [17:0] k;
    reg signed [34:0] high, low;
    reg signed [49:0] product;
    reg signed [60:0] sum;
    reg [3:0] ends;
    reg [2:0] active, lost;
    reg first, incomplete;
    wire signed [31:0] rounded;
    wire saturated;
    round_sat #(61,15,32) convert(sum,rounded,saturated);
    always @(posedge clk) begin
        x <= missing ? 0 : sample;
        k <= gain;
        high <= $signed(x[31:16])*k;
        low <= $signed({1'b0,x[15:0]})*k;
        product <= (high <<< 16) + low;
        if (rst) begin
            first <= 1;
            active <= 0;
            ends <= 0;
            emit <= 0;
            lost <= 0;
        end else begin
            active <= {active[1:0],valid};
            ends <= {ends[2:0],valid && last};
            lost <= {lost[1:0],(missing || degraded) && gain!=0};
            if (active[2]) begin
                sum <= first ? product : sum + product;
                incomplete <= (!first && incomplete) || lost[2];
                first <= ends[2];
            end
            emit <= ends[3];
            if (ends[3]) begin
                partial <= incomplete;
                clip <= saturated;
                result <= rounded;
            end
        end
    end
endmodule
