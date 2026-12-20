// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Pin loopback, independent 125 MHz core. A stopped BCLK exercises both
// the full TX queue and the need to clear an already high serial output.
module tb_live_fifo;
    reg clk=0,bclk=0,fs=0,reset=1,allow=0,tick=0,we=0;
    reg [383:0] tx;
    wire [383:0] rx;
    wire [1:0] pins;
    wire valid,enabled;
    wire [3:0] cap,play;
    wire [4:0] faults;
    reg [383:0] expected[0:7];
    integer rate,group,f,k,lane,slot,checked=0;
    real half;
    reg bit_value;
    always #4 clk=~clk;
    audio_bridge #(8,2,0,0,1,1) dut(.clk(clk),.rst(reset),.hard_reset(reset),
        .bclk(bclk),.fs(fs),.attached(allow),.linked(1'b0),.master(1'b0),
        .sd_in(pins),.sd_out(pins),.tick(tick),.tx_we(we),.tx(tx),.rx(rx),
        .valid(valid),.enabled(enabled),.playback_level(play),.capture_level(cap),
        .faults(faults));
    task fail;
        input [255:0] message;
        begin
            $display("FAIL live_fifo %0s hz=%d batch=%d frame=%d bit=%d tx=%d rx=%d",
                message,48000<<rate,group,f,k,cap,play);
            $finish;
        end
    endtask
    task cycle;
        input mark;
        begin
            fs=mark; #(half); bclk=1; #(half); bclk=0; #0.001;
        end
    endtask
    task load;
        input [383:0] word;
        begin
            @(negedge clk); tx=word; we=1;
            @(negedge clk); we=0;
        end
    endtask
    initial begin
        repeat(4) @(negedge clk); reset=0;
        for(rate=0;rate<2;rate=rate+1) begin
            half=rate ? 20.345 : 40.690;
            for(group=0;group<3;group=group+1) begin
                allow=1; repeat(6) @(negedge clk);
                // Deliberately leave stale storage from the preceding batch.
                // The first boundary must still send only fresh words.
                if(!enabled || cap!==0 || play!==0) fail("flush");
                for(f=0;f<8;f=f+1) begin
                    for(slot=0;slot<16;slot=slot+1)
                        expected[f][24*slot+:24]=24'h810001+slot*13573+group*157+f*257+rate;
                    load(expected[f]);
                end
                load(384'd0); repeat(3) @(negedge clk);
                if(cap!==8 || faults[1]!==1) fail("overflow");
                repeat(9) cycle(0);
                cycle(1);
                for(f=0;f<8;f=f+1) begin
                    for(k=0;k<256;k=k+1) begin
                        for(lane=0;lane<2;lane=lane+1) begin
                            slot=8*lane+k/32;
                            bit_value=k%32<24 ? expected[f][slot*24+23-k%32] : 0;
                            if(pins[lane]!==bit_value) fail("wire order");
                        end
                        cycle(k==255);
                    end
                end
                if(pins!==2'd0) fail("empty replay");
                repeat(6) @(negedge clk);
                if(play!==8 || cap!==0) fail("fill");
                for(f=0;f<8;f=f+1) begin
                    tick=1; @(negedge clk); tick=0;
                    if(valid!==1 || rx!==expected[f]) fail("loopback");
                    checked=checked+1;
                    @(negedge clk);
                end
                load({384{1'b1}});
                repeat(255) cycle(0);
                cycle(1);
                if(pins!==2'b11) fail("expected MSB");
                allow=0; repeat(4) @(negedge clk);
                if(pins!==0 || valid!==0 || enabled!==0) fail("stopped BCLK mute");
            end
        end
        $display("PASS live_fifo rates=2 frames=%0d slots=16 overflow=6 release=6 stale=0",checked);
        $finish;
    end
endmodule
