// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_group_sum;
    reg clk=0, rst=1, keep=1, start=0, present=0;
    reg [2:0] units=0;
    reg [44:0] left=0, right=0;
    wire valid, clipped;
    wire [23:0] pcm_l, pcm_r;
    group_sum dut(clk,rst,keep,start,units,present,left,right,
                  valid,pcm_l,pcm_r,clipped);

    reg [23:0] want_l, want_r;
    reg want_clip;
    integer source, count, pos, rc, trace, fault;

    task step;
        input publish;
        begin
            #4 clk=1;
            #1;
            if (valid !== publish ||
                {pcm_l,pcm_r,clipped} !== (publish ? {want_l,want_r,want_clip} : 49'b0)) begin
                $display("ERROR frame=%0d step=%0d fault=%0d", count,pos,fault);
                $finish;
            end
            #3 clk=0;
        end
    endtask

    initial begin
        count=0;
        fault=0;
        source=$fopen("frames.txt","r");
        trace=$fopen("sums.txt","w");
        step(0);
        rst=0;
        rc=$fscanf(source,"%d %h %h %d",units,want_l,want_r,want_clip);
        while (rc==4) begin
            start=1;
            step(0);
            start=0;
            for(pos=0;pos<6;pos=pos+1) begin
                rc=$fscanf(source,"%d %h %h",present,left,right);
                if (rc!=3) begin $display("ERROR vector"); $finish; end
                step(0);
            end
            step(1);
            $fdisplay(trace,"%06x %06x %b",pcm_l,pcm_r,clipped);
            count=count+1;
            rc=$fscanf(source,"%d %h %h %d",units,want_l,want_r,want_clip);
        end
        // A normal three-box frame with one injected fault. Every output
        // including the previous frame's samples must be gated off.
        for(fault=1;fault<=9;fault=fault+1) begin
            units=fault==1 ? 0 : fault==2 ? 7 : 3;
            start=1;
            step(0);
            for(pos=0;pos<8;pos=pos+1) begin
                present=pos<3;
                if (fault==3 && pos==1) present=0;
                if (fault==4 && pos==4) present=1;
                left=present || (fault==5 && pos==3) ? 45'd32768 : 0;
                right=0;
                keep=!((fault==6 && pos==2) || (fault==7 && pos==6));
                start=fault==8 && pos==3;
                rst=fault==9 && pos==3;
                step(0);
            end
        end
        $fclose(trace);
        $display("PASS %0d stereo results, 9 cancellations",count);
        $finish;
    end
endmodule
