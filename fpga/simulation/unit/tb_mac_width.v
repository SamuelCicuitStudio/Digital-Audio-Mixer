// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_mac_width;
    reg clk=0, rst=1, valid=0, first;
    reg signed [23:0] x;
    reg signed [17:0] k;
    wire signed [47:0] narrow;
    wire signed [63:0] wide;
    wire c48,c64;
    reg signed [63:0] expected, sat, term;
    reg clipped;
    integer i, mode, hits;
    localparam signed [63:0] MAX48=64'sh7fffffffffff;
    localparam signed [63:0] MIN48=-64'sh800000000000;
    mix_mac a(clk,rst,valid,first,x,k,narrow,c48);
    mix_mac #(24,18,64) b(clk,rst,valid,first,x,k,wide,c64);
    always #4 clk=~clk;
    initial begin
        @(negedge clk);
        rst=0;
        hits=0;
        for(mode=0; mode<2; mode=mode+1) begin
            expected=0; sat=0; clipped=0;
            for(i=0;i<=384;i=i+1) begin
                valid=(i<384); first=(i==0);
                x=24'h800000;
                if(mode==0 ? (i<192) : (i%2==0)) k=-18'sd131071;
                else k=18'sd131071;
                @(posedge clk); #1;
                if(i!=0 && {narrow,wide,c48,c64} !== {sat[47:0],expected,clipped,1'b0}) begin
                    $display("FAIL mac_width order %0d row %0d",mode,i);
                    $finish;
                end
                if(i==384 && (wide!==0 || (mode==0 && narrow===0) || (mode==1 && narrow!==0))) begin
                    $display("FAIL mac_width cancellation");
                    $finish;
                end
                term=x*k;
                expected=expected+term;
                sat=sat+term;
                clipped=(sat>MAX48 || sat<MIN48);
                if(sat>MAX48) sat=MAX48;
                if(sat<MIN48) sat=MIN48;
                if(c48) hits=hits+1;
                @(negedge clk);
            end
        end
        $display("PASS mac_width products=768 clips48=%0d",hits);
        $finish;
    end
endmodule
