// SPDX-License-Identifier: CERN-OHL-P-2.0
// Internal registered path to exercise the selected part without board assumptions.
`timescale 1ns/1ps
module betty_probe (
    input wire clk, input wire rst, input wire tick,
    output reg [15:0] sample_id
);
    always @(posedge clk) begin
        if (rst) sample_id <= 16'd0;
        else if (tick) sample_id <= sample_id + 16'd1;
    end
endmodule
