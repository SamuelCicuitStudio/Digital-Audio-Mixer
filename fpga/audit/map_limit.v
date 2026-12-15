// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Reach the 16-bit LINK map boundary through commands, without forcing state.
module tb_map_limit;
    reg clk=0,rst=1,stable=1,tick=0,request=0;
    reg [2:0] kind;
    reg [31:0] epoch=0,sent=0;
    reg [15:0] generation;
    reg [63:0] now=0,target;
    wire [15:0] active;
    wire ack,reject,applied,staged,armed;
    integer n;
    always #4 clk=~clk;
    map_lease dut(clk,rst,stable,tick,request,kind,epoch,sent,generation,
                  now,target,active,ack,reject,applied,staged,armed);
    task fail;
        begin
            $display("FAIL n=%0d epoch=%h kind=%d requested=%h active=%h events=%b",
                     n,epoch,kind,generation,active,{ack,reject,applied,staged,armed});
            $finish;
        end
    endtask
    task send;
        input [2:0] op;
        begin
            kind=op; request=1;
            @(negedge clk); request=0;
            if(applied!==0 || {ack,reject}!==2'b10 && {ack,reject}!==2'b01) fail;
        end
    endtask
    task step;
        begin
            tick=1; now=target; @(negedge clk); tick=0;
        end
    endtask
    task install;
        input [15:0] id;
        begin
            generation=id; target=now+1'b1;
            send(4); if(!ack || staged!==1 || armed!==0) fail;
            send(7); if(!ack || staged!==1 || armed!==1) fail;
            step;
            if({ack,reject,applied,staged,armed}!==5'b00100 || active!==id) fail;
        end
    endtask
    task boundary;
        reg [1:0] replies;
        begin
            target=now+1'b1;
            send(4); replies[1]=ack;
            send(7); replies[0]=ack;
            step;
            if({ack,reject,staged,armed}!==0) fail;
            $display("BOUNDARY epoch=%0d requested=%0d acks=%b applied=%b active=%0d",
                     epoch,generation,replies,applied,active);
        end
    endtask
    initial begin
        repeat(4) @(negedge clk); rst=0;
        generation=1;
        boundary;
        epoch=1; sent=1; @(negedge clk);
        if(active!==0 || staged!==0 || armed!==0) fail;
        for(n=1;n<=65535;n=n+1) install(n[15:0]);
        if(active!==16'hffff) fail;
        generation=0;
        boundary;
        send(6); if(!ack) fail;
        epoch=2; @(negedge clk);
        if(active!==0 || staged!==0 || armed!==0) fail;
        generation=1; target=now+1'b1;
        send(4); if(!reject || staged!==0) fail;
        sent=2; install(1);
        stable=0; @(negedge clk);
        if(active!==0 || staged!==0 || armed!==0) fail;
        $display("PASS map_limit sequential=65535 stale=1 restored=1 withdrawn=1");
        $finish;
    end
endmodule
