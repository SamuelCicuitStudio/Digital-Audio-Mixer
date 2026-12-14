// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_meter;
    `include "phase1.vh"
    reg clk=0, rst=1, valid=0;
    reg [23:0] sample, peak_ref, rms_ref;
    reg [15:0] tag, expected_tag;
    reg end_window;
    reg [23:0] expected_peak, expected_rms;
    wire [23:0] peak,rms;
    wire [15:0] last_tag;
    wire snapshot;
    integer fd, i, fields, due, snapshots;
    peak_rms #(5) dut(clk,rst,valid,sample,tag,snapshot,last_tag,peak,rms);
    always #4 clk=~clk;
    initial begin
        fd=$fopen("meter.hex","r");
        due=-1;
        snapshots=0;
        @(negedge clk);
        // Flush a partially completed square root.
        rst=0; valid=1; sample=24'h800000; tag=7;
        repeat(40) @(negedge clk);
        rst=1;
        @(negedge clk); rst=0;
        for(i=1;i<=METER_ROWS+28;i=i+1) begin
            valid=(i<=METER_ROWS);
            if(valid) begin
                fields=$fscanf(fd,"%h %h %h %h %h",sample,tag,end_window,peak_ref,rms_ref);
                if(fields!=5) begin
                    $display("FAIL meter data %0d",i);
                    $finish;
                end
                if(end_window) begin
                    due=i+27;
                    expected_tag=tag;
                    expected_peak=peak_ref;
                    expected_rms=rms_ref;
                end
            end
            @(posedge clk); #1;
            if(snapshot!==(i==due) ||
               (snapshot && {last_tag,peak,rms}!=={expected_tag,expected_peak,expected_rms})) begin
                $display("FAIL meter cycle %0d, tag %h peak %h RMS %h",i,last_tag,peak,rms);
                $finish;
            end
            if(snapshot) snapshots=snapshots+1;
            @(negedge clk);
        end
        if(snapshots != METER_ROWS/32) begin
            $display("FAIL meter count");
            $finish;
        end
        $fclose(fd);
        $display("PASS meter snapshots=%0d",snapshots);
        $finish;
    end
endmodule
