// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_group;
    reg clk=0,rst=1,tick=0,send=0,heartbeat=1,wr=0;
    reg [7:0] addr;
    reg [31:0] data_a,data_b;
    reg [63:0] now=0;
    wire [21:0] a,b;
    wire leader,follower,usb_a,usb_b;
    reg pc_a=1,pc_b=0;
    // The ownership gate is checked with two attached controllers. Serial
    // payload and rates are exercised in the separate system and bridge tests.
    audio_bridge #(8,2,0,0,1,1) first_usb(.clk(clk),.rst(rst),.bclk(clk),.fs(1'b0),
        .attached(1'b1),.linked(1'b1),.master(leader),.sd_in(2'd0),.tick(1'b0),
        .tx_we(1'b0),.tx(384'd0),.enabled(usb_a));
    audio_bridge #(8,2,0,0,1,1) second_usb(.clk(clk),.rst(rst),.bclk(clk),.fs(1'b0),
        .attached(1'b1),.linked(1'b1),.master(follower),.sd_in(2'd0),.tick(1'b0),
        .tx_we(1'b0),.tx(384'd0),.enabled(usb_b));
    wire [71:0] mask_a,mask_b;
    wire [1727:0] xa,xb;
    wire [31:0] sa,sb;
    wire [287:0] source_a={264'd0,8'h31,now[15:0]};
    wire [287:0] source_b={264'd0,8'h32,now[15:0]};
    wire [1727:0] computer={1272'd0,8'h55,now[15:0],432'd0};
    integer n,i;
    reg [15:0] expected;
    always #4 clk=~clk;
    system_group master(clk,rst,tick,send,1'b1,heartbeat,now,now,
        wr,addr,data_a,sa,12'd1,source_a,pc_a,computer,
        {b[10:0],11'b0},a,leader,mask_a,xa,1'b1,pc_a);
    system_group peer(clk,rst,tick,send,1'b1,heartbeat,now,now,
        wr,addr,data_b,sb,12'd1,source_b,pc_b,{1272'd0,8'h66,now[15:0],432'd0},
        {11'b0,a[21:11]},b,follower,mask_b,xb,1'b1,pc_b);
    task fail;
        begin
            $display("FAIL group n=%0d owner=%b,%b valid=%h,%h data=%h,%h,%h",n,leader,follower,mask_a,mask_b,xb[23:0],xa[311:288],xb[455:432]);
            $finish;
        end
    endtask
    task command;
        input [7:0] offset;
        input [31:0] left,right;
        begin
            wr=1; addr=offset; data_a=left; data_b=right;
            @(negedge clk); wr=0;
        end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0;
        command(0,32'h000a000a,32'h000a000b);
        command(1,16,257);
        command(2,0,10); command(5,11,0);
        command(8,1,1); command(9,1,1);
        command(10,4,4); command(12,5,5);
        command(14,1,1); command(24,262144,262144);
        repeat(10) command(20,0,0);
        repeat(4) @(negedge clk);
        command(22,4,4); command(22,7,7); command(21,0,0);
        for(n=0;n<41;n=n+1) begin
            now=n; heartbeat=n<38;
            if(n==14) begin pc_a=0; pc_b=1; end
            tick=1; @(negedge clk); tick=0;
            repeat(2) @(negedge clk); send=1;
            @(negedge clk); send=0;
            if(n>=6 && n<14 && (leader!==1 || follower!==0)) fail;
            if(n>=7 && n<14) begin
                expected=n-1;
                if(mask_a!==72'h41001 || mask_b!==mask_a ||
                    xb[23:0]!=={8'h31,expected} || xa[311:288]!=={8'h32,expected} ||
                    xb[455:432]!=={8'h55,expected} || xa!==xb) fail;
            end
            if(n>=7 && n<14 && (!usb_a || usb_b)) fail;
            if(usb_a && usb_b) fail;
            if(n>=7 && n<40) begin
                if(master.elected!==10 || peer.elected!==10) fail;
                if(xb[23:0]!=={8'h31,n[15:0]-16'd1} || xa[311:288]!=={8'h32,n[15:0]-16'd1}) fail;
            end
            if(n>=28 && n<40) begin
                if(leader || !follower || usb_a || !usb_b) fail;
                if(mask_a!==72'h41001 || mask_b!==mask_a || xa!==xb ||
                    xa[455:432]!=={8'h66,n[15:0]-16'd1}) fail;
            end
            if(n==40 && (mask_a!==0 || mask_b!==0 || leader || follower)) fail;
            repeat(647) @(negedge clk);
        end
        $display("PASS group active=2 pcm_sources=3 host_injection=2 usb_handoff=1 clock_unchanged=1 timeout=1");
        $finish;
    end
endmodule
