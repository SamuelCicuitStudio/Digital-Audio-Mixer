// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// A fixed-width duplex profile. Reset when changing addressing, profile or
// generation. sample is the next playout ID and advances after tick.
module betty_network #(parameter N=12, AW=2, STREAM=0) (
    input wire clk,rst,tick,
    input wire [63:0] sample,
    input wire [15:0] ticks_left,
    input wire [47:0] device_mac,peer_mac,
    input wire [31:0] device_ip,peer_ip,generation,
    input wire [7:0] rate,
    input wire [(STREAM ? 24 : 24*N)-1:0] capture,
    output wire [(STREAM ? 25 : 24*N)-1:0] playback,
    output wire valid,
    input wire rx_valid,
    input wire [7:0] rx_data,
    output wire tx_valid,
    output wire [7:0] tx_data,
    input wire write,last,
    input wire [7:0] mgmt_byte,
    output wire writable,
    input wire consume,
    output wire management,mgmt_last,
    output wire [7:0] mgmt_head,
    output wire [31:0] missing,rejected,
    output wire [AW:0] high,
    output reg [31:0] malformed,dropped,overruns,arrival,
    input wire serve,
    output wire [AW:0] level,
    output wire [31:0] late,duplicate
);
    localparam SIZE=66+4*N;
    wire take,ready,busy,overrun,fault,refused,audio,bad;
    wire [335:0] header;
    wire word_valid;
    wire [7:0] word_address;
    wire [15:0] word_data;
    wire [63:0] tag;
    wire [(STREAM ? 40 : 24*N)-1:0] pcm;
    reg [31:0] clock_count,received_at;
    reg prev;
    wire [(STREAM ? 24 : 24*N)-1:0] packet_pcm;
    generate if(STREAM) begin: recording
        // Receive slots 0..71 on clocks 9..80. While writing this sample,
        // scan the preceding sample twice per word for the UDP checksum.
        reg [23:0] words [0:255];
        reg [23:0] fetched;
        reg [6:0] phase;
        reg bank,filled,readable;
        wire [7:0] ahead=8'd144-word_address;
        always @(posedge clk) begin
            fetched<=words[{~bank,ahead[7:1]}];
            if(phase>=9 && phase<81)
                words[{bank,phase-7'd9}]<=capture;
            if(rst) begin
                phase<=81; bank<=0; filled<=0; readable<=0;
            end else if(tick) begin
                phase<=1; bank<=~bank; readable<=filled; filled<=0;
            end else if(phase<81) begin
                phase<=phase+1'b1;
                if(phase==80) filled<=1;
            end
        end
        assign packet_pcm=readable ? fetched : 24'd0;
    end else begin: parallel_capture
        assign packet_pcm=capture;
    end endgenerate
    pcm_packet #(N,STREAM) tx(clk,rst || !serve,tick && serve,device_mac,peer_mac,device_ip,peer_ip,generation,rate,
        sample,packet_pcm,take,header,word_valid,word_address,word_data,ready,busy,overrun);
    // 72 words at 192 kHz leave about 113 cycles after the audio IFG.
    // An 80-byte body plus overhead fits. Reject larger writes without
    // holding the one-frame queue forever. Profiles are fixed at startup.
    // 640 bytes accommodates IPv4 MTU 576 and the Ethernet header.
    // Retain the narrower 192 kHz laboratory profiles.
    wire [10:0] max_body=rate==2 ? (N==72 ? 11'd80 : 11'd256) : 11'd640;
    mac_tx #(SIZE) send(clk,rst,ready && serve,busy || (tick && serve),
        header,word_valid,word_address,word_data,ticks_left,write,last,max_body,mgmt_byte,
        writable,take,tx_valid,tx_data,fault);
    mac_rx #(N,STREAM) receive(clk,rst,rx_valid,rx_data,device_mac,peer_mac,device_ip,peer_ip,
        generation,rate,consume,management,mgmt_last,mgmt_head,audio,bad,refused,tag,pcm,serve);
    // The queue holds validity in reset whenever this unit cannot serve.
    // Keep the ownership chain off the wide RAM's physical write enable.
    playout #(N,AW,STREAM) queue(clk,rst || !serve,tick,sample,audio,tag,pcm,playback,valid,missing,rejected,high,level,late,duplicate);
    always @(posedge clk) begin
        if(rst) begin
            prev<=0; clock_count<=0; malformed<=0; dropped<=0; overruns<=0;
            arrival<=0; received_at<=0;
        end else begin
            clock_count<=clock_count+1'b1;
            prev<=rx_valid;
            if(rx_valid && !prev) received_at<=clock_count;
            if(audio && serve) arrival<=received_at;
            if(bad) malformed<=malformed+1'b1;
            if(refused || fault) dropped<=dropped+1'b1;
            if(overrun) overruns<=overruns+1'b1;
        end
    end
endmodule
