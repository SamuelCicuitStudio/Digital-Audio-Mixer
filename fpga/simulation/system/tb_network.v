// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_network;
    reg serve=1;
    reg clk=0,rst=1,tick=0,rv=0,write=0,last=0,consume=0;
    reg [63:0] cursor=0;
    reg [15:0] slack=0;
    reg [287:0] capture;
    reg [7:0] data,byte_in;
    wire [7:0] out,head;
    wire available,management,mgmt_last,valid,tv;
    wire [287:0] playback;
    wire [31:0] missing,rejected,bad,dropped,overruns,arrival;
    wire [2:0] high;
    reg [7:0] incoming[0:1763],expected[0:1007],arp[0:71];
    integer i,n,row,bytes=0,frames=0,gap=99,cycle=0,started=0,offset=0;
    reg [7:0] correct;
    reg [23:0] wanted;
    always #4 clk=~clk;
    betty_network dut(clk,rst,tick,cursor,slack,48'h020000000001,48'h020000000002,
        32'hc0000201,32'hc0000202,32'd7,8'd1,capture,playback,valid,rv,data,tv,out,
        write,last,byte_in,available,consume,management,mgmt_last,head,missing,
        rejected,high,bad,dropped,overruns,arrival,serve,,,);
    task fail;
        begin
            $display("FAIL network clk=%0d frame=%0d byte=%0d out=%h expected=%h cursor=%0d queue=%0d lost=%0d reject=%0d bad=%0d drops=%0d tag=%h",
                cycle,frames,bytes,out,correct,cursor,high,missing,rejected,bad,dropped,dut.tag);
            $finish;
        end
    endtask
    always @(negedge clk) begin
        cycle=cycle+1;
        if(cycle>15000) fail;
        if(tv) begin
            if(bytes==0) begin
                if(gap<12) fail;
                if(frames<8) begin
                    if(frames==0) offset=cycle-started;
                    if(cycle-started!=offset) fail;
                end
            end
            correct=frames<8 ? expected[126*frames+bytes] : arp[bytes];
            if(out!==correct) fail;
            bytes=bytes+1; gap=0;
        end else begin
            gap=gap+1;
            if(bytes>0) begin
                if(bytes!=(frames<8 ? 126 : 72)) fail;
                frames=frames+1; bytes=0;
            end
        end
    end
    task receive;
        input integer packet;
        integer j;
        begin
            for(j=0;j<(packet<0 ? 72 : 126);j=j+1) begin
                rv=1; data=packet<0 ? arp[j] : incoming[126*packet+j];
                @(negedge clk);
            end
            rv=0;
            repeat(13) @(negedge clk);
        end
    endtask
    task process_tick;
        input good;
        integer j;
        begin
            for(j=0;j<12;j=j+1)
                capture[j*24+:24]=631337+cursor*41237+j*3181-8388608;
            #1; started=cycle;
            tick=1; @(negedge clk); tick=0;
            if(valid!==good) fail;
            for(j=0;j<12;j=j+1) begin
                wanted=good ? 1262674+cursor*41237+j*3181-8388608 : 0;
                if(playback[24*j+:24]!==wanted) fail;
            end
            cursor=cursor+1;
        end
    endtask
    initial begin
        $readmemh("network.rx",incoming);
        $readmemh("network.tx",expected);
        $readmemh("network.arp",arp);
        repeat(3) @(negedge clk); rst=0;
        receive(-1);
        if(!management) fail;
        for(i=0;i<60;i=i+1) begin
            write=1; byte_in=arp[i+8]; last=i==59;
            @(negedge clk);
        end
        write=0; last=0;
        if(available) fail;
        for(i=0;i<5;i=i+1) receive(i);
        if(bad || rejected!==1 || high!==4) fail;
        for(n=0;n<4;n=n+1) begin
            process_tick(1);
            repeat(3) receive(-1);
        end
        if(dropped!==12 || frames!=4 || !management || available) fail;
        for(i=5;i<11;i=i+1) receive(i);
        if(bad!==4 || rejected!==3) fail;
        process_tick(0);
        for(i=11;i<14;i=i+1) receive(i);
        for(n=5;n<8;n=n+1) begin
            process_tick(1);
            repeat(256) @(negedge clk);
        end
        if(frames!=8 || !arrival || overruns!=0 || missing!=1) fail;
        slack=300;
        consume=1;
        for(row=0;row<60;row=row+1) begin
            if(!management || head!==arp[row+8] || mgmt_last!==(row==59)) fail;
            @(negedge clk);
        end
        consume=0;
        repeat(80) @(negedge clk);
        if(management || !available || frames!=9) fail;
        // Audio is idle here, but the supervisor still needs discovery.
        serve=0; cursor=0;
        @(negedge clk);
        receive(0);
        process_tick(0);
        receive(-1);
        if(!management || frames!=9 || high!=0) fail;
        consume=1;
        for(i=0;i<60;i=i+1) begin
            if(head!==arp[i+8] || mgmt_last!==(i==59)) fail;
            write=1; byte_in=arp[i+8]; last=i==59;
            @(negedge clk);
        end
        consume=0; write=0; last=0;
        repeat(220) @(negedge clk);
        if(management || !available || frames!=10 || valid || missing) fail;
        $display("PASS network inactive_management=1 capture=8 playout=7 loss=1 invalid=4 refused=3 stalled=12 high=4 launch=%0d",offset);
        $finish;
    end
endmodule
