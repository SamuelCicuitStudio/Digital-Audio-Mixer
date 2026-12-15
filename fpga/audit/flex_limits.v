// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Demonstrate limits of the bounded digital acknowledgement and state codes.
// Fault injection is simulation-only. This file never enters synthesis.
module tb_flex_limits;
    reg clk=0, rst=1, tick=0,request=0,confirm=0;
    reg [31:0] data=0;
    wire [11:0] active,changed;
    wire [1:0] rate;
    wire linked,started;
    wire [5:0] level;
    wire [31:0] txn,summary;
    flex_guard dut(clk,rst,tick,request,confirm,data,active,rate,linked,started,
        changed,level,txn,summary);
    reg [23:0] first;
    wire [2:0] state=txn[26:24];
    integer n,records;
    always #5 clk=~clk;
    task advance; begin @(posedge clk); @(negedge clk); end endtask
    task fail; begin
        $display("FAIL transaction=%d state=%d level=%d active=%h",n,state,level,active);
        $finish;
    end endtask
    initial begin
        records=$fopen("readback.txt","w");
        if(!records)fail;
        advance; rst=0; tick=1; advance;
        for(n=1;n<=4097;n=n+1) begin
            data={12'b0,2'b01,6'b0,n[0] ? 12'h03e : 12'h03f};
            request=1;advance;request=0;
            if(state!==1 || changed!==1 || level!==32) fail;
            repeat(33)advance;
            if(state!==3 || level!==0 || active===data[11:0]) fail;
            $fdisplay(records,"%08x %08x",txn,summary);
            if(n==1)first=txn[23:0];
            if(n==4097)begin
                if(txn[23:0]!==first)fail;
            end else if(n!=1 && txn[23:0]===first)fail;
            confirm=1; data={8'h51,(n==4097 ? first : txn[23:0])}; advance;
            if(state!==4 || level!==0)fail;
            $fdisplay(records,"%08x %08x",txn,summary);
            data[31:24]=8'ha2;advance;confirm=0;
            if(state!==5 || level!==0)fail;
            advance;
            if(state!==6 || level!==0 || active!==data[11:0])fail;
            repeat(32)advance;
            if(state!==0 || changed!==0 || level!==32)fail;
            $fdisplay(records,"%08x %08x",txn,summary);
        end
        // Deposit an illegal idle-state encoding between clock edges.
        dut.state=7;
        data=32'h0004003f; request=1;advance;request=0;
        repeat(64)advance;
        if(state!==7 || level!==0 || changed!==4095 || active!==12'h03e)fail;
        $fdisplay(records,"%08x %08x",txn,summary);
        $fclose(records);
        rst=1;advance;
        if(state!==0 || started!==0 || active!==12'h03f)fail;
        $display("PASS flex_limits transactions=4097 first_reused=4097 fault_muted_ticks=65 reset_recovered=1");
        $finish;
    end
endmodule
