// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_arithmetic;
    `include "count.vh"
    reg clk = 0, rst, valid, first, bypass;
    reg signed [23:0] sample;
    reg signed [17:0] target;
    reg [17:0] step;
    wire signed [17:0] gain;
    wire out_valid, clipped, mac_clipped;
    wire signed [23:0] result;
    wire signed [47:0] total;
    reg [17:0] k;
    reg [23:0] y;
    reg [47:0] acc;
    reg ready, clip, overflow;
    integer fd, i, fields;
    betty_dsp_probe dut(clk,rst,valid,first,bypass,sample,target,step,
                        gain,out_valid,result,clipped,total,mac_clipped);
    always #4 clk = ~clk;
    initial begin
        fd = $fopen("vectors.hex","r");
        if (!fd) begin
            $display("FAIL missing vectors");
            $finish;
        end
        for (i=1; i<=ROWS; i=i+1) begin
            fields = $fscanf(fd,"%h %h %h %h %h %h %h %h %h %h %h %h %h",
                      rst,valid,first,bypass,sample,target,step,k,ready,y,clip,acc,overflow);
            if (fields != 13) begin
                $display("FAIL malformed vector %d",i);
                $finish;
            end
            @(posedge clk);
            #1;
            if ({gain,out_valid,result,clipped,total,mac_clipped} !==
                {k,ready,y,clip,acc,overflow}) begin
                $display("FAIL arithmetic row %d, got %h %b %h %b %h %b",
                        i,gain,out_valid,result,clipped,total,mac_clipped);
                $display("Expected %h %b %h %b %h %b",k,ready,y,clip,acc,overflow);
                $finish;
            end
            @(negedge clk);
        end
        $fclose(fd);
        $display("PASS arithmetic rows=%0d", ROWS);
        $finish;
    end
endmodule
