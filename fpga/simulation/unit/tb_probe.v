// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_probe;
    reg clk = 0, rst = 1, tick = 0;
    wire [15:0] sample_id;
    integer i;
    reg [15:0] expected;
    betty_probe dut(clk, rst, tick, sample_id);
    always #4 clk = ~clk;
    initial begin
        for (i=0; i<70000; i=i+1) begin
            rst = (i == 0 || i == 69990);
            tick = (i % 32 != 5);
            @(posedge clk);
            if (rst) expected = 0;
            else if (tick) expected = expected + 1;
            #1;
            if (sample_id !== expected) begin
                $display("FAIL probe at %d", i);
                $finish;
            end
            @(negedge clk);
        end
        $display("PASS probe cycles=70000");
        $finish;
    end
endmodule
