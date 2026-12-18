// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Inactive rows must remain invisible until the same admission decision
// as the parallel queue. Inject different data on rejected writes.
module tb_stream_queue;
    reg clk=0,rst=1,tick=0,commit=0;
    always #4 clk=~clk;
    reg [63:0] cursor=64'hffffffffffffff7f,tag;
    reg [39:0] item=0;
    reg [1727:0] packet;
    wire [1727:0] previous;
    wire [24:0] stream;
    wire [146:0] a,b;
    integer i,n,j,words=0;
    playout #(72,8) control(clk,rst,tick,cursor,commit,tag,packet,previous,
        a[146],a[145:114],a[113:82],a[81:73],a[72:64],a[63:32],a[31:0]);
    playout #(72,8,1) candidate(clk,rst,tick,cursor,commit,tag,item,stream,
        b[146],b[145:114],b[113:82],b[81:73],b[72:64],b[63:32],b[31:0]);
    task fail;
        begin
            $display("FAIL stream_queue cursor=%h slot=%d data=%h control=%h candidate=%h",
                cursor,j,stream,a,b);
            $finish;
        end
    endtask
    always @(negedge clk) if(!rst && a!==b) fail;
    task put;
        input integer offset;
        input [23:0] salt;
        input accept_frame;
        begin
            tag=cursor+{{32{offset[31]}},offset};
            for(j=0;j<72;j=j+1) begin
                packet[24*j+:24]=tag[23:0]^salt^j;
                item={1'b1,tag[7:0],j[6:0],packet[24*j+:24]};
                @(negedge clk); item=0; repeat(3) @(negedge clk);
            end
            repeat(6) @(negedge clk);
            commit=accept_frame; @(negedge clk); commit=0;
        end
    endtask
    initial begin
        repeat(5) @(negedge clk); rst=0;
        for(i=255;i>=0;i=i-1) put(i,0,1);
        put(256,24'hffff00,1); put(-1,24'hdead00,1);
        put(3,24'hcafe00,1); put(1,24'hface00,0);
        if(b[72:64]!==256 || b[113:82]!==3) fail;
        for(n=0;n<512;n=n+1) begin
            tick=1; @(negedge clk); tick=0;
            if(!b[146]) fail;
            repeat(3) @(negedge clk);
            for(j=0;j<72;j=j+1) begin
                if(stream!=={1'b1,previous[24*j+:24]} ||
                   stream[23:0]!==(cursor[23:0]^j)) fail;
                words=words+1;
                @(negedge clk);
            end
            cursor=cursor+1'b1;
            put(255,0,1);
        end
        rst=1; @(negedge clk); rst=0;
        tick=1; @(negedge clk); tick=0;
        repeat(4) @(negedge clk);
        if(stream!==0 || b[145:114]!==1 || words!=36864) fail;
        $display("PASS stream_queue frames=512 slots=%0d occupancy=256",words);
        $finish;
    end
endmodule
