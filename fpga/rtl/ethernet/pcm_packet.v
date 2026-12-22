// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Fixed-profile UDP packet. One frame per packet. The Linux-facing control
// port supplies the neighbour and local addresses at a muted profile reset.
module pcm_packet #(parameter N=12, STREAM=0, parameter [7:0] DIRECTION=8'd1) (
    input wire clk,rst,capture,
    input wire [47:0] device_mac,peer_mac,
    input wire [31:0] device_ip,peer_ip,generation,
    input wire [7:0] rate,
    input wire [63:0] sample,
    input wire [(STREAM ? 24 : 24*N)-1:0] pcm,
    input wire take,
    output wire [335:0] header,
    output wire word_valid,
    output wire [7:0] word_address,
    output wire [15:0] word_data,
    output reg ready,busy,overrun
);
    localparam [15:0] IP_LEN=52+4*N;
    localparam [15:0] UDP_LEN=32+4*N;
    localparam [7:0] CHANNELS=N;
    localparam [15:0] PORT=40112;
    localparam BITS=8*(24+4*N);
    localparam SCAN=STREAM ? 192 : BITS;
    wire [191:0] prefix={24'h425001,DIRECTION,generation,sample[31:0],sample,rate,CHANNELS,16'd1};
    wire [SCAN-1:0] encoding;
    reg [SCAN-1:0] scan;
    reg [15:0] identifier;
    reg [23:0] pseudo,ip_sum,udp_sum;
    reg [16:0] ip_fold,udp_fold;
    reg [15:0] ip_check,udp_check;
    reg [9:0] left;
    reg [2:0] finish;
    wire [15:0] folded=~(udp_fold[15:0]+udp_fold[16]);
    assign header={peer_mac,device_mac,16'h0800,16'h4500,IP_LEN,identifier,
        16'h4000,16'h4011,ip_check,device_ip,peer_ip,PORT,PORT,UDP_LEN,udp_check};
    // Store each word as the checksum consumes it, in countdown order.
    assign word_valid=left!=0 && !rst;
    assign word_address=left[7:0]-1'b1;
    genvar i;
    generate if(STREAM) begin: streamed
        assign encoding=prefix;
        assign word_data=left>2*N ? scan[191:176] :
            left[0] ? {pcm[7:0],8'd0} : pcm[23:8];
    end else begin: parallel_words
        wire [32*N-1:0] data;
        for(i=0;i<N;i=i+1) begin: channel
            assign data[32*(N-i)-1-:32]={pcm[24*i+:24],8'b0};
        end
        assign encoding={prefix,data};
        assign word_data=scan[BITS-1-:16];
    end endgenerate
    always @(posedge clk) begin
        pseudo<=device_ip[31:16]+device_ip[15:0]+peer_ip[31:16]+peer_ip[15:0];
        if(rst) begin
            ready<=0; busy<=0; overrun<=0; left<=0; finish<=0;
        end else begin
            overrun<=capture && (busy || ready);
            if(take) ready<=0;
            if(capture && !busy && !ready) begin
                busy<=1;
                scan<=encoding;
                identifier<=sample[15:0];
                ip_sum<=pseudo+24'h4500+IP_LEN+sample[15:0]+24'h4000+24'h4011;
                udp_sum<=pseudo+24'd17+UDP_LEN+UDP_LEN+PORT+PORT;
                left<=BITS/16;
            end else if(left!=0) begin
                udp_sum<=udp_sum+word_data;
                scan<=scan<<16;
                left<=left-1'b1;
                if(left==1) finish<=1;
            end else if(finish==1) begin
                ip_fold<=ip_sum[15:0]+ip_sum[23:16];
                udp_fold<=udp_sum[15:0]+udp_sum[23:16];
                finish<=2;
            end else if(finish==2) begin
                ip_check<=~(ip_fold[15:0]+ip_fold[16]);
                udp_check<=folded==0 ? 16'hffff : folded;
                finish<=0;
                ready<=1;
                busy<=0;
            end
        end
    end
endmodule
