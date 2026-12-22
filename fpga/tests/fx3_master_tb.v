// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Abstract GPIF action model. These two-cycle outputs are an assumption,
// not a simulation of Cypress silicon, PLL timing or the USB DMA engine.
module fx3_master_tb;
    reg clk=0, pclk=0, reset=1, tick=0;
    always #4 clk=~clk;
    always #9.921 pclk=~pclk;
    reg [14:0] rom[0:18];
    reg [4:0] state=0;
    wire [14:0] action=rom[state];
    reg [2:0] delay1=0, pins=0;
    reg [15:0] drive1,drive2;
    wire online=pins[0], rd=pins[1], strobe=pins[2];
    tri [15:0] dq;
    assign dq=strobe && !rd ? drive2 : 16'bz;
    wire ready, enabled, valid, lost;
    wire [287:0] playback;
    wire [5:0] level;
    reg [287:0] capture;
    fx3_pcm dut(clk,reset,tick,1'b1,capture,48'b0,playback,valid,pclk,online,
                rd,strobe,ready,dq,enabled,level,lost);
    integer tx=0,rx=0,played=0,sent=0,cycle=0,rxstall=0,txstall=0,rate;
    integer i,j;
    reg [1023:0] path;
    localparam FRAMES=128;
    function automatic [23:0] sample(input integer frame,slot);
        sample=24'hac1000+frame*12+slot;
    endfunction
    function automatic [15:0] packet(input integer wordno,input integer play);
        integer slot,frame;
        reg [31:0] value;
        begin
            slot=wordno%24/2; frame=wordno/24;
            value={sample(frame,slot),8'b0};
            if(play) value=value^32'h80000000;
            else if(slot==0) value[7:0]=frame;
            else if(slot==5) value[7:0]=8'hb3;
            packet=wordno%2 ? value[31:16] : value[15:0];
        end
    endfunction
    wire dma=action[1] ? (rx<24*FRAMES && cycle%47!=3) :
                         (tx<24*FRAMES && cycle%41!=4);
    always @(posedge pclk) if(!reset) begin
        cycle<=cycle+1;
        state<=ready && dma ? action[9:5] : action[14:10];
        delay1<=action[2:0]; pins<=delay1;
        drive2<=drive1;
        if(action[9:5]!=action[14:10] && ready && !dma) begin
            if(action[1] && rx<24*FRAMES) rxstall<=rxstall+1;
            if(!action[1] && tx<24*FRAMES) txstall<=txstall+1;
        end
        if(action[3]) begin
            if(!rd || !ready || rx>=24*FRAMES) $fatal(1,"invalid read action");
            if(rx%24==8) begin
                if(dq[15:8]!==packet(rx,0)>>8 || dq[7:6]!==0) $fatal(1,"level metadata");
            end else if(dq!==packet(rx,0)) $fatal(1,"capture word %d %h",rx,dq);
            rx<=rx+1;
        end
        if(action[4]) begin
            if(rd || !ready || tx>=24*FRAMES) $fatal(1,"invalid write action");
            drive1<=packet(tx,1); tx<=tx+1;
        end
        if(strobe) begin
            if(!ready || dut.reading!==rd || ^dq===1'bx) $fatal(1,"lost transfer or contention");
            if(rd) sent<=sent+1;
            else played<=played+1;
            if(!rd && dq!==packet(tx-1,1)) $fatal(1,"playback word");
        end
    end
    initial begin #4000000; $fatal(1,"timeout"); end
    initial begin
        if(!$value$plusargs("rom=%s",path) || !$value$plusargs("rate=%d",rate)) $fatal(1,"arguments");
        $readmemh(path,rom);
        repeat(6) @(negedge pclk);
        reset=0;
        wait(enabled && level>=3);
        for(j=0;j<FRAMES;j=j+1) begin
            @(negedge clk);
            for(i=0;i<12;i=i+1) capture[24*i+:24]=sample(j,i);
            tick=1;
            @(negedge clk);
            tick=0;
            if(!valid || lost) $fatal(1,"missed deadline %d",j);
            for(i=0;i<12;i=i+1)
                if(playback[24*i+:24] !== (sample(j,i)^24'h800000)) $fatal(1,"wrong playback");
            repeat((125000000/rate)-2) @(negedge clk);
        end
        wait(rx==24*FRAMES);
        repeat(8) @(posedge pclk);
        if(tx!=24*FRAMES || played!=tx || sent!=rx || dut.rd || dut.wr || lost ||
           !rxstall || !txstall || !dut.cap_empty) $fatal(1,"incomplete");
        $display("PASS GPIF master %d Hz, %d words each way, capture/playback stalls %d/%d",
                 rate,rx,rxstall,txstall);
        $finish;
    end
endmodule
