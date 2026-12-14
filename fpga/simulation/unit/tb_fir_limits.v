// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_fir_limits;
    localparam signed [31:0] ONE = 32'sh20000000;
    reg clk=0, rst=1, valid=0, bypass=0;
    reg signed [31:0] x;
    reg [511:0] coefficients;
    wire ready, out_valid, clipped;
    wire signed [31:0] y;
    integer i, checks;
    always #4 clk=~clk;
    stream_fir #(16) fir(clk,rst,valid,bypass,ready,x,coefficients,out_valid,y,clipped);

    task submit;
        input signed [31:0] value, expected;
        input overflow;
        integer j;
        begin
            x=value;
            valid=1;
            #1;
            if(ready!==1) begin
                $display("FAIL fir_limits handshake");
                $finish;
            end
            for(j=0;j<=20;j=j+1) begin
                @(negedge clk);
                valid=0;
                if(out_valid!==(j==20)) begin
                    $display("FAIL fir_limits latency");
                    $finish;
                end
            end
            if({y,clipped}!=={expected,overflow}) begin
                $display("FAIL fir_limits check %0d got %h/%b expected %h/%b",checks,y,clipped,expected,overflow);
                $finish;
            end
            checks=checks+1;
        end
    endtask

    initial begin
        checks=0;
        @(negedge clk);
        rst=0;
        coefficients={480'b0,ONE};
        submit(32'h7fffffff,32'h7fffffff,0);
        repeat(16) submit(0,0,0);
        coefficients={16{ONE}};
        for(i=1;i<=16;i=i+1) submit(32'h100000,i*32'h100000,0);
        // A full window of most-negative samples times most-negative coefficients
        // reaches +2^66 before rounding. A 67-bit signed sum would wrap.
        coefficients={16{32'h80000000}};
        repeat(16) submit(32'h80000000,32'h7fffffff,1);
        coefficients={16{ONE}};
        submit(32'h80000000,32'h80000000,1);
        rst=1;
        @(negedge clk); rst=0;
        submit(0,0,0);
        coefficients={448'b0,ONE,32'b0};
        bypass=1;
        submit(-7,-7,0);
        bypass=0;
        submit(13,-7,0);
        $display("PASS fir_limits taps=16 checks=%0d",checks);
        $finish;
    end
endmodule
