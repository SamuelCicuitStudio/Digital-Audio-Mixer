// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Independent ADC pattern generator and DAC bit checker. Drive a new sample
// on each frame and compare every transmitted bit including its padding.
module serial_peer #(parameter RATE=96000,SLOTS=8,LANES=2,I2S=0,INVERT=0,OFFSET=1) (
    output reg finished
);
    localparam W=24*SLOTS*LANES;
    localparam N=32*SLOTS;
    localparam real HALF=500000000.0/(RATE*N);
    reg clk=0,rst=1,bclk=0,fs=0,tick=0,we=0;
    reg [LANES-1:0] din;
    wire [LANES-1:0] dout;
    reg [W-1:0] tx,reference;
    wire [W-1:0] rx;
    wire valid,enabled;
    wire [3:0] pl,cl;
    wire [31:0] count,stamp;
    wire [4:0] faults;
    integer i,j,l,source,slot,idx;
    reg [23:0] value;
    reg desired;
    always #4 clk=~clk;
    audio_bridge #(SLOTS,LANES,I2S,INVERT,OFFSET,0) dut(
        clk,rst,bclk,fs,1'b0,1'b1,1'b0,din,dout,tick,we,tx,
        rx,valid,enabled,pl,cl,count,stamp,faults,);
    function [23:0] pattern;
        input integer frame,channel;
        begin
            if(frame==0 && channel==0) pattern=24'h800000;
            else if(frame==1 && channel==1) pattern=24'h7fffff;
            else pattern=(frame*321327+channel*12781)^24'h9ae375;
        end
    endfunction
    task fail;
        begin
            $display("FAIL serial rate=%0d slots=%0d offset=%0d frame=%0d bit=%0d channel=%0d out=%b expected=%b faults=%b",RATE,SLOTS,OFFSET,j,i,l,dout,desired,faults);
            $display("en=%b cl=%h w=%b r=%b empty=%b tx=%h queue=%h shift=%h reset=%b fs=%b",enabled,cl,dut.to_peer.wp,dut.to_peer.rp,dut.empty_out,tx[23:0],dut.queued[23:0],dut.serial.transmit[N-1-:32],dut.breset,fs);
            $finish;
        end
    endtask
    task clock_bit;
        begin
            #(HALF-1.0); bclk=1; #(HALF); bclk=0; #1;
        end
    endtask
    task send;
        input integer tag;
        begin
            @(negedge clk);
            for(l=0;l<SLOTS*LANES;l=l+1) tx[24*l+:24]=pattern(tag+103,l);
            we=1; @(negedge clk); we=0;
        end
    endtask
    initial begin
        finished=0; fs=(I2S!=0)^INVERT; din=0;
        repeat(3) clock_bit;
        rst=0;
        repeat(6) @(negedge clk);
        send(0);
        repeat(8) clock_bit;
        fs=(I2S==0)^INVERT;
        for(l=0;l<LANES;l=l+1) begin
            value=pattern(0,l*SLOTS);
            din[l]=OFFSET ? 0 : value[23];
        end
        clock_bit;
        for(j=0;j<12;j=j+1) begin
            send(j+1);
            for(i=0;i<N;i=i+1) begin
                fs=(I2S ? (i>=31 && i<N-1) : i==N-1)^INVERT;
                idx=i+1-OFFSET;
                for(l=0;l<LANES;l=l+1) begin
                    slot=l*SLOTS+i/32;
                    value=pattern(j+103,slot);
                    desired=0;
                    if(i%32<24) desired=value[23-i%32];
                    if(dout[l]!==desired) fail;
                    source=l*SLOTS+(idx%N)/32;
                    value=pattern(j+idx/N,source);
                    din[l]=0;
                    if(idx%32<24) din[l]=value[23-idx%32];
                end
                clock_bit;
            end
            repeat(5) @(negedge clk);
            if(pl!=1) fail;
            tick=1; @(negedge clk); tick=0;
            for(l=0;l<SLOTS*LANES;l=l+1) reference[24*l+:24]=pattern(j,l);
            if(rx!==reference || valid!==1 || count!=j+1 || faults!==0 || !enabled) fail;
        end
        finished=1;
    end
endmodule
