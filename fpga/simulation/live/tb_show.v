// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Eight live inputs and two USB returns on four wedges and stereo Main.
// Change only the bass send to the drummer, then mute the house.
module tb_show;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr=0;
    reg [31:0] data=0,frame=0;
    reg [287:0] adc=0,usb=0;
    wire [287:0] pfl;
    wire [335:0] matrix,pcm;
    wire [47:0] phones;
    wire complete,ready;
    wire [31:0] status;
    reg [31:0] cfg[0:758];
    reg [47:0] commands[0:197];
    reg [335:0] expected[0:37];
    integer n,k,t,here,limit;
    always #4 clk=~clk;
    system_mixer #(1) mixer(clk,rst,tick,wr,addr,data,frame,12'd0,12'h0ff,adc,usb,
        24'd0,25'd0,72'd0,12'h0ff,1'b1,1'b0,matrix,complete,status,pfl);
    live_console desk(clk,rst,tick,1'b1,complete,2'd1,12'h0ff,12'h0ff,pfl,matrix,
                     wr,addr,data,pcm,phones,ready,);
    initial begin
        $readmemh("show.cfg",commands); $readmemh("show.pcm",expected); $readmemh("system.cfg",cfg);
        for(k=0;k<8;k=k+1) adc[24*k+:24]=(k+1)*65536;
        usb[23:0]=-65536; usb[47:24]=-131072;
        repeat(4) @(negedge clk); rst=0;
        wr=1;
        for(k=0;k<585;k=k+1) begin addr=1024+k; data=cfg[k]; @(negedge clk); end
        addr=2048; data=0; @(negedge clk);
        addr=16'h0d00; data=32'h04000013; @(negedge clk);
        for(k=0;k<72;k=k+1) begin {addr,data}=commands[k]; @(negedge clk); end
        here=72; limit=72;
        for(n=0;n<38;n=n+1) begin
            frame=n;
            if(n==1) limit=144;
            if(n==19) limit=198;
            for(t=0;t<1302;t=t+1) begin
                tick=t==0; wr=here<limit;
                if(wr) begin {addr,data}=commands[here]; here=here+1; end
                @(negedge clk);
            end
            if(matrix!==expected[n] || !complete || mixer.error ||
               (n>0 && (ready!==1 || pcm!==expected[n-1])) ||
               (n>1 && phones!=={24'd8192,24'd8192})) begin
                $display("FAIL show frame=%d m=%h want=%h pcm=%h pfl=%h",n,matrix,expected[n],pcm,phones);
                $finish;
            end
        end
        $display("PASS show sources=10 monitors=4 bass_only=1 house_mute=1 cue=1 frames=38");
        $finish;
    end
endmodule
