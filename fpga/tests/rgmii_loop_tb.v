// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Use the mixer packetizer and both real MACs. Only the delayed PHY clock
// and wire corruption are modeled here. The receiving oscillator is free-running.
module rgmii_loop_tb #(parameter LIVE=0);
    localparam N=LIVE ? 72 : 12;
    reg clk=0,core=0,rst=0,tick=0,write=0,last=0,consume=0;
    reg [7:0] payload=0;
    reg [63:0] sample=0;
    reg [24*N-1:0] pcm=0;
    always #4 clk=~clk;
    always #3.997 core=~core;
    localparam A=48'h020000000001,B=48'h020000000002;
    localparam IP_A=32'h0a000001,IP_B=32'h0a000002;
    wire [335:0] header;
    wire [15:0] word_data;
    wire [7:0] address,tx_byte,rx_byte,head;
    wire ready,busy,overrun,take,word_valid,writable,tx_valid,tx_fault;
    // Model a PC sending playback (02). The mixer's capture format (01)
    // must be rejected by the receiver if it echoes back.
    pcm_packet #(.N(N),.DIRECTION(8'd2)) packet(clk,rst,tick,A,B,IP_A,IP_B,32'd7,8'd1,
        sample,pcm,take,header,word_valid,address,word_data,ready,busy,overrun);
    mac_tx #(66+4*N) tx(clk,rst,ready,busy||tick,header,word_valid,address,word_data,
        16'd2000,write,last,11'd1514,payload,writable,take,tx_valid,tx_byte,tx_fault);
    wire forwarded,control,rx_valid,dropped;
    wire [3:0] pins;
    reg corrupt=0;
    rgmii_tx launch(clk,rst,tx_valid,tx_byte,forwarded,control,pins);
    wire #2 delayed=forwarded;
    rgmii_rx capture(delayed,delayed,core,rst,1'b1,pins^{3'b000,corrupt},control,rx_valid,rx_byte,dropped);
    wire management,tail,audio,malformed,refused;
    wire [63:0] tag;
    wire [(LIVE ? 40 : 24*N)-1:0] decoded;
    mac_rx #(N,LIVE) rx(core,rst,rx_valid,rx_byte,B,A,IP_B,IP_A,32'd7,8'd1,consume,
        management,tail,head,audio,malformed,refused,tag,decoded,1'b1);
    integer frames=0,errors=0,i;
    always @(negedge core) if(!rst) begin
        if(audio) begin
            if(tag!==sample || (!LIVE && decoded!==pcm)) $fatal(1,"PCM mismatch");
            frames=frames+1;
        end
        if(malformed) errors=errors+1;
        if(refused) $fatal(1,"Management refused");
    end
    always @(posedge clk) if(!rst && (tx_fault || overrun || dropped))
        $fatal(1,"Unexpected interface drop");
    task send;
        begin
            @(negedge clk); sample=sample+1; tick=1;
            @(negedge clk); tick=0;
        end
    endtask
    reg play=0;
    wire [8:0] level;
    wire [24:0] playback;
    generate if(LIVE) begin: stream
        playout #(72,8,1) queue(.clk(core),.rst(rst),.tick(play),.cursor(sample),
            .incoming(audio),.tag(tag),.pcm(decoded),.playback(playback),.level(level));
    end endgenerate
    task check_playout;
        integer j;
        if(LIVE) begin
            wait(level==1);
            @(negedge core); play=1;
            @(negedge core); play=0;
            repeat(3) @(negedge core);
            for(j=0;j<N;j=j+1) begin
                if(playback!=={1'b1,pcm[j*24+:24]}) $fatal(1,"Playout slot %d",j);
                @(negedge core);
            end
        end
    endtask
    initial begin
        #1 rst=1;
        repeat(30) @(negedge clk); rst=0;
        repeat(20) @(negedge clk);
        for(i=0;i<N;i=i+1) pcm[i*24+:24]=24'h84216a+i*7381;
        send(); wait(frames==1); check_playout();
        send(); wait(tx_valid); repeat(65) @(negedge clk);
        corrupt=1; @(negedge clk); corrupt=0;
        wait(errors==1);
        if(LIVE && level!==0) $fatal(1,"Corrupt payload committed");
        pcm=~pcm; send(); wait(frames==2); check_playout();
        for(i=0;i<1514;i=i+1) begin
            @(negedge clk);
            if(!writable) $fatal(1,"Mailbox busy");
            write=1; last=i==1513; payload=i ^ (i>>8);
        end
        @(negedge clk); write=0; last=0;
        wait(management);
        for(i=0;i<1514;i=i+1) begin
            @(negedge core);
            if(!management || head!==(i[7:0]^i[15:8]) || tail!==(i==1513))
                $fatal(1,"Mailbox mismatch at byte %d",i);
            consume=1;
        end
        @(negedge core); consume=0;
        repeat(100) @(posedge core);
        if(frames!=2 || errors!=1 || management) $fatal(1,"Bad frame counts");
        $display("PASS RGMII loop: PCM%0d, CRC rejection, recovery and management",N);
        $finish;
    end
    initial #100000 $fatal(1,"Timeout frames=%d errors=%d",frames,errors);
endmodule
