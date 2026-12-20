// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_live;
    reg clk=0,rst=1,tick=0,enable=1,complete=1,wr=0;
    reg [15:0] addr=0;
    reg [31:0] data=0;
    reg [11:0] inputs=12'h0ff,available=12'h0ff;
    reg [335:0] matrix=0;
    reg [287:0] taps=0;
    wire [335:0] pcm;
    wire [47:0] phones;
    wire ready;
    wire [31:0] status;
    integer n,k,cycles,worst=0,total=0;
    always #4 clk=~clk;
    live_console dut(clk,rst,tick,enable,complete,2'd1,inputs,available,taps,matrix,
                     wr,addr,data,pcm,phones,ready,status);
    task fail;
        input [255:0] why;
        begin
            $display("FAIL live %0s frame=%0d time=%d pcm=%h cue=%h status=%h",why,total,cycles,pcm,phones,status);
            $finish;
        end
    endtask
    task send;
        input [15:0] a;
        input [31:0] d;
        begin
            addr=a; data=d; wr=1; @(negedge clk); wr=0;
        end
    endtask
    task frame;
        begin
            tick=1; @(negedge clk); tick=0; cycles=0;
            while(ready!==1 && cycles<520) begin @(negedge clk); cycles=cycles+1; end
            if(cycles>519 || ready!==1 || ^pcm===1'bx) fail("deadline, reset or X");
            if(cycles>worst) worst=cycles;
            if(pcm[191:0]!==0) fail("input socket driven");
            repeat(12) @(negedge clk);
            total=total+1;
        end
    endtask
    task upload;
        input bad;
        begin
            for(k=0;k<50;k=k+1)
                send(16'h2400+k,k%5==0 ? (k==0 ? 32'h10000000 : 32'h20000000) :
                    (bad && k==4 ? 32'h20000000 : 0));
            send(16'h2440,1);
            repeat(3) @(negedge clk);
        end
    endtask
    initial begin
        repeat(6) @(negedge clk); rst=0;
        matrix[24*8+:24]=24'd3000000; matrix[24*9+:24]=-24'sd1999999;
        matrix[24*10+:24]=24'd7; matrix[24*11+:24]=24'd62500;
        matrix[335:288]={-24'sd2000000,24'd4000000};
        taps[24*6+:24]=-24'sd741101;
        frame;
        if(pcm!==matrix || phones!==0) fail("unity / boot mute");
        send(16'h0d00,32'h80000016);
        for(n=0;n<35;n=n+1) begin
            frame;
            if(pcm!==matrix) fail("PFL leaked");
        end
        if(phones!=={-24'sd741101,-24'sd741101}) fail("PFL");
        available[6]=0; frame; if(phones!==0) fail("invalid PFL");
        send(16'h0d00,32'h80000029);
        repeat(68) frame;
        if(phones!=={-24'sd1999999,-24'sd1999999} || pcm!==matrix) fail("AFL");
        send(16'h0d00,32'h40000030);
        repeat(54) frame;
        if(phones!=={-24'sd1000000,24'd2000000}) fail("stereo cue");
        send(16'h2641,2000000); frame;
        if(pcm[335:288]!=={-24'sd1000000,24'd2000000}) fail("stereo protection");
        send(16'h2441,1500000); frame;
        if(pcm[215:192]!==1500000 || pcm[239:216]!==matrix[239:216]) fail("mono protection");
        send(16'h24c2,0); repeat(34) frame;
        if(pcm[239:216]!==0 || pcm[287:240]!==matrix[287:240]) fail("private monitor mute");
        upload(1);
        if(status[0]!==1 || status[4]!==0) fail("unstable filter");
        send(16'h2400,1); send(16'h2402,0); send(16'h2440,1);
        repeat(3) @(negedge clk); if(status[0]!==1) fail("incomplete bank");
        upload(0); if(status[4]!==1) fail("valid bank");
        repeat(68) frame;
        if(status[2]!==1 || status[4]!==0 || status[0]!==0) fail("swap");
        enable=0; repeat(3) @(negedge clk);
        if(ready!==0 || phones!==0 || pcm!==0) fail("hard stop");
        enable=1; send(16'h2441,8388607); frame;
        if(pcm[215:192]!==1500000) fail("half gain");
        inputs[8]=1; frame; if(pcm[215:192]!==0) fail("direction");
        complete=0; tick=1; @(negedge clk); tick=0;
        if(ready!==0 || phones!==0 || pcm!==0) fail("missing frame");
        complete=1; frame;
        tick=1; @(negedge clk); tick=0; repeat(120) @(negedge clk);
        tick=1; @(negedge clk); tick=0;
        if(ready!==0 || dut.late!==1) fail("overrun");
        frame;
        $display("PASS live frames=%0d deadline=%0d cue=3 guards=4 filters=10 stereo=1",total,worst);
        $finish;
    end
endmodule
