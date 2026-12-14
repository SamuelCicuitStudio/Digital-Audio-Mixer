// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One state per ramp. Zero step holds, all ones reaches any target in one tick.
module gain_ramp #(parameter BITS=18) (
    input wire clk, rst, tick,
    input wire signed [BITS-1:0] target,
    input wire [BITS-1:0] step,
    output reg signed [BITS-1:0] current
);
    wire signed [BITS:0] delta = {target[BITS-1],target} - {current[BITS-1],current};
    wire signed [BITS:0] limit = {1'b0,step};
    always @(posedge clk) begin
        if (rst) current <= 0;
        else if (tick) begin
            if (delta > limit) current <= current + step;
            else if (delta < -limit) current <= current - step;
            else current <= target;
        end
    end
endmodule
