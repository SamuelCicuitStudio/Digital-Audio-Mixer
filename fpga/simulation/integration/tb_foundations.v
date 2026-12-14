// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_foundations;
    `include "phase1.vh"
    reg clk=0, rst=1, valid=0, first, write_coeff=0;
    reg [2:0] bypass;
    reg [3:0] op, address;
    reg [31:0] data, fir_ref, iir_ref;
    reg [17:0] target, step;
    reg [1:0] word_select=0;
    wire ready, out_valid, clipped, snapshot;
    wire [15:0] sum_word, last_tag;
    wire [23:0] result, peak, rms;
    reg [23:0] pcm_ref, p, r, expected_peak, expected_rms;
    reg [63:0] sum_ref;
    reg [15:0] tag, expected_tag;
    reg clip_ref, publish;
    integer fd, i, j, fields, clock_id, due, count, snapshots, aborted;
    betty_foundations dut(clk,rst,valid,first,bypass,ready,data[23:0],target,step,
                          write_coeff,address,data,word_select,sum_word,out_valid,
                          clipped,result,snapshot,last_tag,peak,rms);
    always #4 clk=~clk;

    task check_edge;
        input expect_audio;
        begin
            @(posedge clk); #1;
            clock_id=clock_id+1;
            if(rst) due=-1;
            if(out_valid!==expect_audio || (!expect_audio && clipped!==0)) begin
                $display("FAIL foundations valid row %0d clk %0d",i,clock_id);
                $finish;
            end
            if(snapshot!==(clock_id==due) ||
               (snapshot && {peak,rms,last_tag}!=={expected_peak,expected_rms,expected_tag})) begin
                $display("FAIL foundations meter row %0d clk %0d",i,clock_id);
                $finish;
            end
            if(snapshot) snapshots=snapshots+1;
        end
    endtask

    initial begin
        fd=$fopen("lane.hex","r");
        clock_id=0; due=-1; count=0; snapshots=0; aborted=0;
        @(negedge clk);
        for(i=1;i<=LANE_ROWS;i=i+1) begin
            fields=$fscanf(fd,"%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
                op,address,data,target,step,bypass,first,fir_ref,iir_ref,pcm_ref,
                clip_ref,sum_ref,publish,tag,p,r);
            if(fields!=16 || op>3) begin
                $display("FAIL foundations data row %0d",i);
                $finish;
            end
            rst=(op==0); write_coeff=(op==1); valid=(op>=2);
            #1;
            if(ready !== valid) begin
                $display("FAIL foundations ready row %0d",i);
                $finish;
            end
            check_edge(0);
            @(negedge clk);
            valid=0; write_coeff=0;
            if(op==3) begin
                for(j=1;j<data;j=j+1) begin
                    check_edge(0);
                    @(negedge clk);
                end
                rst=1;
                check_edge(0);
                @(negedge clk);
                aborted=aborted+1;
            end
            if(op==2) begin
                count=count+1;
                for(j=1;j<=25;j=j+1) begin
                    word_select=j%4;
                    bypass=~bypass;
                    // Deliberate write and input attempts during a busy transaction.
                    write_coeff=(j==4); valid=(j==6);
                    check_edge(j==25);
                    if(ready !== (j==25) || (j>=2 && sum_word !== sum_ref[16*word_select +: 16])) begin
                        $display("FAIL foundations busy or wide sum row %0d cycle %0d",i,j);
                        $finish;
                    end
                    if(dut.fir_valid !== (j==14) || dut.iir_valid !== (j==24) ||
                      (j==14 && dut.filtered!==fir_ref) || (j==24 && dut.equalized!==iir_ref) ||
                      (j==25 && {result,clipped}!=={pcm_ref,clip_ref})) begin
                        $display("FAIL foundations row %0d cycle %0d FIR %h/%h IIR %h/%h PCM %h/%h clip %b/%b",
                            i,j,dut.filtered,fir_ref,dut.equalized,iir_ref,result,pcm_ref,clipped,clip_ref);
                        $finish;
                    end
                    @(negedge clk);
                end
                if(publish) begin
                    due=clock_id+28;
                    expected_tag=tag; expected_peak=p; expected_rms=r;
                end
            end
        end
        for(j=0;j<30;j=j+1) begin
            check_edge(0);
            @(negedge clk);
        end
        $fclose(fd);
        $display("PASS foundations samples=%0d snapshots=%0d aborts=%0d latency=25",count,snapshots,aborted);
        $finish;
    end
endmodule
