// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_decay;
    `include "phase1.vh"
    reg clk=0, rst=1, valid=0;
    reg signed [31:0] sample;
    reg [159:0] coefficients;
    wire ready, out_valid, clipped;
    wire signed [31:0] y;
    integer fd, fields, row, n, i, count;
    reg active;
    stream_biquad dut(clk,rst,valid,1'b0,ready,sample,coefficients,out_valid,y,clipped);
    always #4 clk=~clk;
    initial begin
        fd=$fopen("decay.hex","r");
        count=0;
        for(row=0;row<DECAY_ROWS;row=row+1) begin
            fields=$fscanf(fd,"%h %h",coefficients,n);
            if(fields!=2 || n<1024) begin
                $display("FAIL decay data");
                $finish;
            end
            rst=1; valid=0; active=0;
            @(negedge clk);
            rst=0; valid=1;
            for(i=0;i<n;i=i+1) begin
                sample=(i==0) ? 32'sd67108864 : 0;
                #1;
                if(ready!==1) begin
                    $display("FAIL decay handshake");
                    $finish;
                end
                repeat(10) @(negedge clk);
                count=count+1;
                if(out_valid!==1 || clipped!==0 || ^y===1'bx || (i>=n-1024 && y!==0)) begin
                    $display("FAIL decay case %0d sample %0d value %h",row,i,y);
                    $finish;
                end
                if(y!=0) active=1;
            end
            if(!active) begin
                $display("FAIL decay missing impulse");
                $finish;
            end
        end
        $fclose(fd);
        $display("PASS decay cases=%0d samples=%0d",DECAY_ROWS,count);
        $finish;
    end
endmodule
