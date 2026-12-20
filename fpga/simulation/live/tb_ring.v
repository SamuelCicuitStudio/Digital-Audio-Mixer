// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_ring;
    reg clk=0,tick=0,rst=1,valid=1,write=0;
    reg [335:0] pcm=0;
    wire [31:0] a,b;
    reg [31:0] index=12;
    integer n,j,period,level;
    always #4 clk=~clk;
    live_ring left(clk,rst,tick,valid,pcm,write,index,a);
    live_ring right(clk,rst,tick,valid,pcm,write,32'd13,b);
    initial begin
        repeat(4) @(negedge clk); rst=0;
        for(j=0;j<3;j=j+1) begin
            period=48<<j;
            write=1; @(negedge clk); write=0;
            for(n=0;n<period*115;n=n+1) begin
                level=100000+120000*(n/(16*period));
                pcm[311:288]=$rtoi(level*$sin(6.28318530718*n/period));
                pcm[335:312]=$rtoi(400000*$sin(6.28318530718*n/period));
                tick=1; @(negedge clk); tick=0; repeat(2) @(negedge clk);
            end
            if(a[15:0]!==16*period || b[15:0]!==0) begin
                $display("FAIL ring j=%0d a=%h b=%h",j,a,b); $finish;
            end
            valid=0; @(negedge clk); valid=1;
            if(a[15:0]!==0) begin $display("FAIL ring stale"); $finish; end
        end
        $display("PASS ring hz=1000 rates=3 analyzers=2 steady=0 invalidate=1");
        $finish;
    end
endmodule
