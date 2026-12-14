// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_fabric_live;
    reg clk=0,rst=1,open=0,wr=0,commit=0,we=0,start=0;
    reg [31:0] data,apply_at,frame,digest;
    reg [7:0] generation;
    wire configured,pending,fault,busy,done,out_valid,partial,clip;
    wire [7:0] applied;
    wire [5:0] dest;
    wire signed [31:0] result;
    integer count=0,cycles=0,i,expected;
    always #4 clk=~clk;
    betty_fabric #(512) dut(clk,rst,open,wr,commit,data,apply_at,generation,
        we,8'd191,32'sd1600,start,frame,configured,pending,fault,applied,
        busy,done,out_valid,dest,result,partial,clip,1'b0);
    task fail;
        begin
            $display("FAIL fabric_live clk=%0d bus=%0d value=%0d gen=%0d pending=%b",cycles,dest,result,applied,pending);
            $finish;
        end
    endtask
    task tick;
        begin
            @(negedge clk);
            cycles=cycles+1;
            if (fault!==0 || cycles>2200) fail;
            if (out_valid===1) begin
                if(dest!==count[5:0] || result!==expected || partial!==0 || clip!==0) fail;
                count=count+1;
            end
        end
    endtask
    task upload;
        input [17:0] coefficient;
        begin
            open=1; tick; open=0;
            digest=32'h42545901;
            wr=1;
            for(i=0;i<64;i=i+1) begin
                data={5'b0,1'b1,8'd191,coefficient};
                digest={digest[26:0],digest[31:27]}^data;
                tick;
            end
            wr=0; commit=1; data=digest; tick; commit=0;
            if(!pending) fail;
        end
    endtask
    task launch;
        begin
            we=1; tick; we=0;
            start=1; tick; start=0;
            if(!busy) fail;
        end
    endtask
    initial begin
        tick; rst=0;
        generation=1; apply_at=32'hffffffff;
        upload(18'd32768);
        frame=apply_at; expected=1600; launch;
        generation=2; apply_at=0;
        upload(-18'sd32768);
        if(!busy || applied!=1) fail;
        while(busy) tick;
        if(count!=64 || !done) fail;
        frame=0; expected=1400; launch;
        if(applied!=2 || pending) fail;
        while(busy) tick;
        if(count!=128 || !done) fail;
        frame=1; launch;
        repeat(7) tick;
        rst=1; tick; rst=0;
        repeat(25) begin
            tick;
            if(configured || busy || done || out_valid || pending) fail;
        end
        $display("PASS fabric_live fanout=64 outputs=%0d wrap=1 concurrent=1 reset=1",count);
        $finish;
    end
endmodule
