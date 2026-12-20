// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// External FS leads by one bit. Emulate both edges of the translated
// STM32 return budget, including arrival AFTER the next rising edge.
module tb_sai;
    reg clk=1,rst=1,fs=0;
    reg [1:0] sd=0;
    wire [383:0] rx;
    wire complete;
    reg [383:0] want;
    integer bit_number,slot,k,ch,rate,frame,checked=0;
    reg [1:0] bits;
    real half,arrival;
    serial_audio #(8,2,0,0,2) dut(clk,rst,fs,sd,,384'd0,rx,,complete,);
    task cycle;
        input mark;
        begin
            clk=0; fs=mark;
            sd<=#(arrival) bits;
            #(half-1.0);
            if(mark && frame>0) begin
                if(complete!==1 || rx!==want) begin
                    $display("FAIL sai frame=%d rate=%d delay=%f rx=%h want=%h",frame,rate,arrival,rx,want);
                    $finish;
                end
                checked=checked+1;
            end
            #1 clk=1; #(half);
        end
    endtask
    initial begin
        for(rate=0;rate<2;rate=rate+1) begin
            half=rate ? 20.345 : 40.690;
            for(k=0;k<2;k=k+1) begin
                arrival=k ? 28.0 : 7.5;
                frame=0; rst=1; bits=0; repeat(4) cycle(0);
                rst=0; cycle(1);
                for(frame=1;frame<=5;frame=frame+1) begin
                    for(slot=0;slot<16;slot=slot+1)
                        want[24*slot+:24]=24'h801001 ^ (slot*24'h4173f) ^ (frame*24'h5d127);
                    for(bit_number=0;bit_number<256;bit_number=bit_number+1) begin
                        for(ch=0;ch<2;ch=ch+1) begin
                            slot=8*ch+bit_number/32;
                            bits[ch]=bit_number%32<24 ? want[24*slot+23-bit_number%32] : 0;
                        end
                        cycle(bit_number==255);
                    end
                end
            end
        end
        $display("PASS sai rates=2 frames=%0d slots=16 early_ps=7500 late_ps=28000",checked);
        $finish;
    end
endmodule
