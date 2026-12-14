// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_meters;
    reg clk=0,rst=1,observe=0;
    reg [31:0] tag=0;
    reg [1199:0] samples;
    reg [49:0] clipped;
    reg [7:0] address;
    wire [31:0] value,published,missed;
    wire ready;
    reg [63:0] sum[0:49];
    reg [23:0] peaks[0:49];
    reg signed [63:0] x;
    reg [63:0] mag;
    integer i,n,w,checks;
    always #4 clk=~clk;
    meter_bank dut(clk,rst,observe,tag,samples,clipped,address,value,published,missed,ready);
    task fail;
        begin
            $display("FAIL meters window=%0d n=%0d i=%0d addr=%0d got=%h tag=%h",w,n,i,address,value,published);
            $finish;
        end
    endtask
    task read_check;
        input [7:0] location;
        input [31:0] expect;
        begin
            address=location; @(negedge clk);
            if(value!==expect) fail;
            checks=checks+1;
        end
    endtask
    initial begin
        checks=0; samples=0; clipped=0;
        repeat(4) @(negedge clk); rst=0;
        read_check(3,0);
        observe=1; @(negedge clk); observe=0;
        repeat(47) @(negedge clk); // interrupt a scan
        for(w=0;w<3;w=w+1) begin
            for(i=0;i<50;i=i+1) begin sum[i]=0; peaks[i]=0; end
            for(n=0;n<64;n=n+1) begin
                tag=w*64+n;
                for(i=0;i<50;i=i+1) begin
                    x=w==0 ? -(i*100+n*33) : w==1 ? -8388608 : 0;
                    samples[24*i+:24]=x[23:0];
                    clipped[i]=n==i && w==0;
                    sum[i]=sum[i]+x*x;
                    mag=x<0 ? -x : x;
                    if(mag>peaks[i]) peaks[i]=mag[23:0];
                end
                observe=1; @(negedge clk); observe=0;
                repeat(249) @(negedge clk);
                if(w==0 && ready!==0) fail;
                if(w>0 && published!==w*64-1) fail;
                @(negedge clk);
            end
            if(!ready || published!==tag || missed!==1) fail;
            for(i=0;i<50;i=i+1) begin
                read_check(i,{w==0,7'd0,peaks[i]});
                read_check(64+i,sum[i]>>6);
                read_check(128+i,sum[i]>>38);
            end
        end
        read_check(50,0);
        rst=1; repeat(2) @(negedge clk); read_check(0,0);
        if(ready || missed!=0 || checks!=453) fail;
        $display("PASS meters taps=50 snapshots=3 samples=192 interrupted=1 readings=453 cycles=250");
        $finish;
    end
endmodule
