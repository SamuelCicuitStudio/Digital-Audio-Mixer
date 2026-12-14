// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module fifo_trial #(parameter FASTER=0)(output reg finished);
    reg wc=0,rc=0,clear=0,send=0,read=0;
    wire [31:0] head;
    wire full,empty,over,under;
    wire [3:0] depth_w,depth_r;
    reg [31:0] sent=0,received=0;
    integer dropped=0,missed=0,high=0;
    frame_fifo #(32,3) queue(wc,rc,clear,send,read,sent,head,full,empty,over,under,depth_w,depth_r);
    always #10 wc=~wc;
    initial begin
        #3.213;
        forever begin
            if(FASTER) #9.999; else #10.001;
            rc=~rc;
        end
    end
    task fail;
        begin
            $display("FAIL fifo fast=%d sent=%d received=%d data=%h depths=%d,%d",FASTER,sent,received,head,depth_w,depth_r);
            $finish;
        end
    endtask
    always @(posedge wc) begin
        if(send && !full) sent<=sent+1'b1;
        if(depth_w>8) fail;
        if(depth_w>high) high=depth_w;
    end
    always @(negedge wc) if(over) dropped=dropped+1;
    always @(posedge rc) begin
        if(read && !empty) begin
            if(head!==received) fail;
            received<=received+1'b1;
        end
        if(depth_r>8 || (empty && head!==0)) fail;
    end
    always @(negedge rc) if(under) missed=missed+1;
    initial begin
        finished=0;
        #1; clear=1; #54.137; clear=0;
        repeat(5) @(negedge wc);
        send=1;
        repeat(15) @(negedge wc);
        if(sent!=8 || !full) fail;
        send=0;
        @(negedge rc); read=1;
        repeat(17) @(negedge rc);
        read=0;
        if(!empty || received!=8 || missed==0 || dropped==0) fail;
        @(negedge wc); send=1;
        repeat(4) @(negedge rc);
        read=1;
        repeat(40000) @(negedge wc);
        send=0;
        repeat(15) @(negedge rc);
        read=0;
        if(sent!=received || received<39000 || high!=8) fail;
        @(negedge wc); send=1;
        repeat(6) @(negedge wc);
        send=0;
        #2.9; clear=1; #27.193; clear=0;
        repeat(6) @(negedge rc);
        if(!empty || depth_w!=0 || depth_r!=0 || head!==0) fail;
        received=sent;
        @(negedge wc); send=1;
        @(negedge wc); send=0;
        repeat(6) @(negedge rc);
        read=1;
        @(negedge rc); read=0;
        if(sent!=received || !empty) fail;
        $display("FIFO fast=%0d delivered_tag=%0d refused=%0d empty_requests=%0d high=%0d",FASTER,received,dropped,missed,high);
        finished=1;
    end
endmodule

module tb_fifo;
    wire slow,fast;
    fifo_trial #(0) q0(slow);
    fifo_trial #(1) q1(fast);
    initial begin
        wait(slow && fast);
        $display("PASS fifo trials=2 clocks=40000 ppm=100 order=1 async_reset=1");
        $finish;
    end
    initial begin #1000000; $display("FAIL fifo timeout"); $finish; end
endmodule
