// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_room;
    reg clk=0,rst=1,tick=0,run=1,wr=0;
    reg [47:0] dry=0;
    reg [7:0] addr=0;
    reg [31:0] data;
    reg [287:0] taps=0;
    reg [1:0] rate=0;
    wire [47:0] mix;
    wire valid;
    wire [31:0] status;
    integer n,j,t,max_time=0;
    always #4 clk=~clk;
    live_room dut(clk,rst,tick,run,rate,taps,dry,wr,addr,data,mix,valid,status);
    task fail;
        input [255:0] why;
        begin $display("FAIL room %0s rate=%0d n=%0d age=%0d mix=%h",why,rate,n,dut.age,mix); $finish; end
    endtask
    task set_value;
        input [7:0] a;
        input [31:0] d;
        begin addr=a; data=d; wr=1; @(negedge clk); wr=0; end
    endtask
    task frame;
        begin
            tick=1; @(negedge clk); tick=0; t=0;
            while(!valid && t<78) begin @(negedge clk); t=t+1; end
            if(t>max_time) max_time=t;
            if(!valid || t>=78 || ^mix===1'bx) fail("deadline or X");
        end
    endtask
    initial begin
        repeat(4) @(negedge clk); rst=0;
        for(j=0;j<3;j=j+1) begin
            rate=j;
            set_value(1,64); set_value(2,32'h18080);
            repeat(129) frame;
            dry={-24'sd400000,24'd800000}; frame;
            if(mix!==dry) fail("dry feed");
            dry=0;
            for(n=1;n<=(1493<<rate);n=n+1) begin
                frame;
                if(n<64 && mix!==0) fail("unwritten");
                if(n==64 && mix!=={-24'sd100000,24'd200000}) fail("delay");
                if(n==128 && mix!=={-24'sd25000,24'd50000}) fail("repeat");
                if(n==(1429<<rate) && mix[23:0]!==25000) fail("left room");
                if(n==(1493<<rate) && mix[47:24]!==-24'sd12500) fail("right room");
            end
            run=0; @(negedge clk); run=1; frame;
            if(mix!==0) fail("stale after stop");
        end
        set_value(16,16384); set_value(2,128); set_value(1,32767);
        repeat(132) frame;
        taps[23:0]=24'd1600000; frame; taps=0;
        for(n=1;n<=32767;n=n+1) begin
            frame;
            if(n<32767 && mix!==0) fail("wrap or stale");
        end
        if(mix!=={24'd200000,24'd200000}) fail("wrap");
        tick=1; repeat(2) @(negedge clk); tick=0; repeat(2) @(negedge clk);
        if(valid || !status[3]) fail("late");
        frame;
        if(mix!==0) fail("late tail");
        $display("PASS room rates=3 taps=10 max_clocks=%0d delay=32767 local_send=1 stale=0",max_time);
        $finish;
    end
endmodule
