// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_lease;
    reg clk=0,rst=1,stable=1,tick=0,request=0,valid=0;
    reg [31:0] epoch=56,e=56,t1,t2,t3,t4;
    reg [15:0] gen=1;
    reg [63:0] now=8,target=50;
    reg [2:0] kind;
    wire [15:0] active,delay;
    wire signed [15:0] phase;
    wire ack,reject,applied,staged,armed,strobe,fault;
    integer i;
    always #4 clk=~clk;
    map_lease map(clk,rst,stable,tick,request,kind,epoch,e,gen,now,target,
        active,ack,reject,applied,staged,armed);
    link_stamps stamp(clk,rst,valid,t1,t2,t3,t4,strobe,fault,phase,delay);
    task fail;
        begin
            $display("FAIL lease gen=%d ack=%d reject=%d now=%d phase=%d delay=%d",active,ack,reject,now,phase,delay);
            $finish;
        end
    endtask
    task cmd;
        input [2:0] op;
        input good;
        begin
            kind=op; request=1; @(negedge clk); request=0;
            if(ack!==good || reject!==!good) fail;
        end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0;
        cmd(7,0); cmd(4,1); cmd(4,1);
        e=55; cmd(7,0); e=56;
        target=51; cmd(7,0); target=50; cmd(7,1);
        tick=1; now=49; @(negedge clk);
        if(!armed || active!=0) fail;
        now=50; @(negedge clk); tick=0;
        if(active!==1 || !applied || staged) fail;
        cmd(6,1); cmd(4,0);
        gen=2; target=55; cmd(4,1);
        tick=1; now=55; @(negedge clk); tick=0;
        if(!reject || active!=1 || staged) fail;
        stable=0; @(negedge clk);
        if(active!=0) fail;
        for(i=-100;i<=100;i=i+1) begin
            t1=32'hfffffff0; t2=t1+83+i; t3=t2+22; t4=t3+83-i;
            valid=1; @(negedge clk); valid=0;
            repeat(2) @(negedge clk);
            if(phase!==i[15:0] || delay!==83 || strobe!==1 || fault) fail;
        end
        t1=10; t2=3; t3=8; t4=5; valid=1; @(negedge clk); valid=0;
        repeat(2) @(negedge clk);
        if(strobe!==0 || fault!==1) fail;
        $display("PASS lease timestamps=201 wrap=1 stale=1 timeout=1 commit=1");
        $finish;
    end
endmodule
