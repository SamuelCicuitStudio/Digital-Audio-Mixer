// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_history;
    reg clk=0,rst=1,tick=0,enable=1,ready=0,response=0,error=0;
    reg [31:0] dry,offset=0,generation=3,frame,payload=0;
    reg [63:0] returned;
    wire req,strobe,wet;
    wire [63:0] tag;
    wire [31:0] addr,result,bypassed,discarded,invalid;
    integer n;
    always #4 clk=~clk;
    history_guard #(8192,64) guard(clk,rst,tick,enable,dry,offset,generation,frame,
        req,ready,addr,tag,response,error,returned,payload,strobe,wet,result,
        bypassed,discarded,invalid);
    task fail;
        begin
            $display("FAIL history frame=%0d data=%h tag=%h counters=%d %d %d",frame,result,tag,bypassed,discarded,invalid);
            $finish;
        end
    endtask
    task next_frame;
        input [31:0] count;
        input effect;
        begin
            frame=count; dry=frame+100;
            tick=1; @(negedge clk); tick=0;
            if(count==0) begin if(strobe) fail; end
            else if(!strobe || wet!==effect || result!==(effect ? count+999 : count+99)) fail;
        end
    endtask
    task answer;
        input [63:0] ident;
        input failed;
        begin
            returned=ident; error=failed; response=1; payload=1000+ident[31:0];
            @(negedge clk); response=0;
        end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0;
        next_frame(0,0);
        for(n=1;n<6;n=n+1) begin
            offset=n*4;
            repeat(20) @(negedge clk);
            next_frame(n,0);
            if(req!==1 || addr!==8192 || tag!==64'h300000000) fail;
        end
        ready=1; @(negedge clk); answer(64'h300000000,0);
        offset=60; next_frame(6,0);
        if(addr!==8252 || !req) fail;
        @(negedge clk); answer(64'h300000006,0); answer(64'h300000006,0);
        next_frame(7,1); @(negedge clk); answer(64'h300000007,1);
        offset=64; next_frame(8,0); if(req) fail;
        offset=3; next_frame(9,0); if(req) fail;
        offset=8; next_frame(10,0); @(negedge clk);
        answer(64'h30000000a,0); generation=4;
        next_frame(11,0); @(negedge clk); answer(64'h30000000b,0);
        answer(64'h40000000b,0);
        next_frame(12,1);
        if(invalid!==2 || discarded!==4 || bypassed!==10) fail;
        rst=1; @(negedge clk); rst=0;
        generation=5; next_frame(0,0);
        @(negedge clk); answer(64'h40000000c,0); next_frame(1,0);
        if(discarded!==1) fail;
        $display("PASS history blocked_frames=5 invalid=2 fallback=10 stale_after_reset=1");
        $finish;
    end
endmodule
