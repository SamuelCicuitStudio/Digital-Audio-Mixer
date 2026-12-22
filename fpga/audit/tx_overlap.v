// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Compare against a frozen Z packetizer and MAC with renamed modules.
// Revoke service while the previous frame drains, fill the other bank,
// abort the checksum scan, then restart. Check every transmitted byte.
module tb_tx_overlap;
    parameter N=72;
    localparam SIZE=66+4*N;
    reg clk=0,rst=1,serve=0,tick=0;
    reg [63:0] sample=0;
    reg [24*N-1:0] pcm=0;
    wire ready,busy,overrun,take,valid,writable,fault;
    wire z_ready,z_busy,z_overrun,z_take,z_valid,z_writable,z_fault;
    wire [7:0] data,z_data;
    wire [8*SIZE-1:0] frame;
    wire [335:0] header;
    wire word_valid;
    wire [7:0] address;
    wire [15:0] word_data;
    reg write=0,last=0;
    reg [7:0] control=0;
    wire reset=rst || !serve;
    wire capture=tick && serve;
    always #4 clk=~clk;
    pcm_packet_z #(N) old_tx(clk,reset,capture,48'd2,48'd5,32'd3,32'd4,32'd7,
        8'd2,sample,pcm,z_take,frame,z_ready,z_busy,z_overrun);
    mac_tx_z #(SIZE) old_mac(clk,rst,z_ready && serve,z_busy || capture,
        frame,16'd651,write,last,9'd80,control,z_writable,z_take,z_valid,z_data,z_fault);
    pcm_packet #(N) tx(clk,reset,capture,48'd2,48'd5,32'd3,32'd4,32'd7,
        8'd2,sample,pcm,take,header,word_valid,address,word_data,ready,busy,overrun);
    mac_tx #(SIZE) mac(clk,rst,ready && serve,busy || capture,
        header,word_valid,address,word_data,16'd651,write,last,11'd80,control,
        writable,take,valid,data,fault);
    integer cycle,i,bytes=0,swaps=0,aborts=0,overlaps=0;
    initial begin
        for(cycle=0;cycle<10000;cycle=cycle+1) begin
            @(negedge clk);
            if({ready,busy,overrun,take,valid,writable,fault} !==
               {z_ready,z_busy,z_overrun,z_take,z_valid,z_writable,z_fault} ||
               (valid && (data!==z_data || ^data===1'bx))) begin
                $display("FAIL divergent TX cycle=%d",cycle);
                $finish;
            end
            if(valid) bytes=bytes+1;
            if(take) swaps=swaps+1;
            if(valid && word_valid) overlaps=overlaps+1;
            rst=cycle<4 || cycle==4218;
            serve=cycle%997!=238 && cycle%997!=224;
            if(!serve && busy) aborts=aborts+1;
            tick=cycle%997==8 || cycle%997==90 || cycle%997==226 || cycle%997==311 ||
                 cycle%997==481 || cycle%997==735;
            write=cycle%997>=555 && cycle%997<615;
            last=cycle%997==614;
            control=cycle[7:0];
            if(tick) begin
                sample=sample+1;
                for(i=0;i<N;i=i+1) pcm[24*i+:24]=$random;
            end
        end
        if(swaps<10 || overlaps==0 || aborts==0)
            $display("FAIL coverage swaps=%d overlap=%d aborts=%d",swaps,overlaps,aborts);
        else $display("PASS tx_overlap channels=%0d swaps=%0d bytes=%0d overlap=%0d aborts=%0d",
            N,swaps,bytes,overlaps,aborts);
        $finish;
    end
endmodule
