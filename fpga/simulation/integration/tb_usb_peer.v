// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Controller's PCM side. USB enumeration, packets and PD are external.
module tb_usb_peer;
    reg clk=0,bclk=0,rst=1,fs=0,attach=0,linked=0,master=0;
    reg din=0,tick=0,write=0;
    reg [95:0] capture=0;
    wire [95:0] playback;
    wire dout,valid,enabled;
    wire [3:0] pl,cl;
    wire [31:0] count,stamp;
    wire [4:0] faults;
    integer ticks=0,i;
    reg [31:0] previous=0;
    always #4 clk=~clk;
    audio_bridge #(4,1,0,0,1,1) usb(clk,rst,bclk,fs,attach,linked,master,
        din,dout,tick,write,capture,playback,valid,enabled,pl,cl,count,stamp,faults);
    task fail;
        begin
            $display("FAIL usb_peer tick=%d count=%d valid=%b rx=%h levels=%d,%d faults=%b",ticks,count,valid,playback,pl,cl,faults);
            $finish;
        end
    endtask
    task pulse;
        input marker,bit_value;
        begin
            fs=marker; din=bit_value;
            #11; bclk=1; #11; bclk=0; #1;
        end
    endtask
    task align;
        begin
            repeat(6) pulse(0,0);
            pulse(1,0);
        end
    endtask
    task packet;
        input [23:0] value;
        integer j;
        begin
            for(j=0;j<128;j=j+1)
                pulse(j==127,j%32<24 ? value[23-(j%32)] : 0);
            repeat(6) @(negedge clk);
        end
    endtask
    task consume;
        input good;
        input [23:0] expected;
        begin
            @(negedge clk); tick=1;
            @(negedge clk); tick=0;
            ticks=ticks+1;
            if(count!==ticks || stamp<=previous || valid!==good || playback!=={4{expected}}) fail;
            previous=stamp;
            repeat(5) @(negedge clk);
        end
    endtask
    initial begin
        repeat(4) pulse(0,0);
        rst=0;
        consume(0,0);
        attach=1;
        align;
        packet(24'habcde1); consume(1,24'habcde1);
        if(!enabled || !faults[2]) fail;
        // Short and missing frame marker, then reacquire a complete frame.
        repeat(100) pulse(0,1);
        pulse(1,0);
        repeat(130) pulse(0,1);
        pulse(1,0);
        packet(24'h82);
        consume(1,24'h82);
        if(!faults[4]) fail;
        for(i=0;i<11;i=i+1) packet(i+700);
        // One more BCLK records the overflow strobe into the sticky latch.
        pulse(0,0); repeat(6) @(negedge clk);
        if(pl!==8 || !faults[3]) fail;
        for(i=0;i<8;i=i+1) consume(1,i+700);
        // BCLK is stopped and capture FIFO fills without affecting ticks.
        write=1; capture={4{24'hcafedd}};
        repeat(12) @(negedge clk);
        write=0;
        if(cl!==8 || !faults[1]) fail;
        repeat(3) consume(0,0);
        if(!faults[0] || cl!==0) fail;
        align;
        packet(24'hff8080); consume(1,24'hff8080);
        packet(24'hf11123);
        linked=1; master=0;
        repeat(6) @(negedge clk);
        consume(0,0);
        if(enabled || dout || pl!=0 || cl!=0) fail;
        master=1;
        align; packet(24'hbeef23); consume(1,24'hbeef23);
        if(!enabled) fail;
        attach=0;
        repeat(5) @(negedge clk);
        consume(0,0);
        attach=1;
        align; packet(24'h822113); consume(1,24'h822113);
        $display("PASS usb_peer ticks=%0d loss=1 overflow=1 framing=1 roles=3 reconnect=1",ticks);
        $finish;
    end
endmodule
