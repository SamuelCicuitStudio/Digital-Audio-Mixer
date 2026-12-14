// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_round_sat;
    reg signed [11:0] value;
    wire signed [6:0] result;
    wire clip;
    integer i, magnitude, expected, residue;
    reg overflow;
    round_sat #(12,3,7) dut(value,result,clip);
    initial begin
        for (i=-2048; i<=2047; i=i+1) begin
            value = i;
            magnitude = (i<0) ? -i : i;
            expected = magnitude / 8;
            residue = magnitude % 8;
            if (residue>4 || (residue==4 && expected%2==1)) expected=expected+1;
            if (i<0) expected = -expected;
            overflow = (expected>63 || expected< -64);
            if (expected>63) expected=63;
            if (expected< -64) expected=-64;
            #1;
            if (result !== expected[6:0] || clip !== overflow) begin
                $display("FAIL round_sat input=%0d",i);
                $finish;
            end
        end
        $display("PASS round_sat cases=4096");
        $finish;
    end
endmodule
