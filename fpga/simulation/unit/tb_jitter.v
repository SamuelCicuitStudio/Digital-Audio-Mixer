// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_jitter;
    reg clk=0,rst=1,tick=0,rx=0;
    reg [63:0] cursor,tag;
    reg [1727:0] data;
    wire [1727:0] playback;
    wire valid;
    wire [8:0] level,high;
    wire [31:0] lost,rejected,late,duplicate;
    integer i,n,j,checks;
    always #4 clk=~clk;
    playout #(72,8) dut(clk,rst,tick,cursor,rx,tag,data,playback,valid,
        lost,rejected,high,level,late,duplicate);
    task fail;
        begin
            $display("FAIL jitter n=%0d tag=%h value=%h valid=%b level=%0d high=%0d lost=%0d rejected=%0d late=%0d duplicate=%0d",
                n,cursor,playback[23:0],valid,level,high,lost,rejected,late,duplicate);
            $finish;
        end
    endtask
    task put;
        input integer offset;
        begin
            tag=cursor+{{32{offset[31]}},offset};
            for(j=0;j<72;j=j+1) data[24*j+:24]=tag[23:0]^j;
            rx=1; @(negedge clk); rx=0;
        end
    endtask
    initial begin
        cursor=64'hffffffffffffff7f; checks=0;
        repeat(4) @(negedge clk); rst=0;
        // Reversed writes through the 64-bit rollover. Reject late, duplicate
        // and one-window-ahead packets without disturbing any valid slot.
        for(i=255;i>=0;i=i-1) put(i);
        put(256); put(3); put(-1);
        if(high!==256 || level!==256 || rejected!==3 || late!==1 || duplicate!==1) fail;
        for(n=0;n<65536;n=n+1) begin
            tick=1; @(negedge clk); tick=0;
            if(valid!==1 || level!==255) fail;
            for(j=0;j<72;j=j+1) begin
                if(playback[24*j+:24]!==(cursor[23:0]^j)) fail;
                checks=checks+1;
            end
            cursor=cursor+1'b1; put(255);
        end
        if(lost!==0 || checks!=4718592) fail;
        rst=1; @(negedge clk); rst=0;
        tick=1; put(0); tick=0;
        if(playback!==0 || level!==0 || late!==1 || valid || lost!==1) fail;
        put(0);
        tick=1; put(1); tick=0;
        if(!valid || level!==1 || playback[23:0]!==cursor[23:0]) fail;
        $display("PASS jitter samples=65536 words=4718592 occupancy=256 reordered=256 late=2 duplicate=1 rollover=1");
        $finish;
    end
endmodule
