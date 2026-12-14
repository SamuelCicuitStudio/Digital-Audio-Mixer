// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Interrupt a running mixer while its source bank is only partly written.
// A missing ADC on the replacement frame must never replay the old value.
module tb_interrupted;
    reg clk=0, rst=1, tick=0, wr=0;
    reg [31:0] data=0, tag=0, digest;
    reg [15:0] addr=0;
    reg [11:0] mask=1;
    wire [335:0] dac;
    wire complete;
    wire [31:0] status;
    integer i,n,lost,checked;
    always #4 clk=~clk;
    system_mixer m(clk,rst,tick,wr,addr,data,tag,12'd0,12'd1,
        {264'b0,24'h123456},288'b0,1728'b0,1728'b0,72'b0,mask,1'b0,1'b0,
        dac,complete,status);
    task edge_tick;
        input [11:0] inputs;
        begin
            mask=inputs; tick=1; @(negedge clk); tick=0;
            tag=tag+1'b1;
        end
    endtask
    task scene;
        input integer rows;
        begin
            wr=1; addr=2304; data=0; @(negedge clk);
            digest=32'h42545901;
            for(i=0;i<rows;i=i+1) begin
                addr=2305; data=32'h04008000;
                digest={digest[26:0],digest[31:27]}^data;
                @(negedge clk);
            end
            addr=2306; data=digest; @(negedge clk); wr=0;
        end
    endtask
    initial begin
        lost=0; checked=0;
        repeat(4) @(negedge clk); rst=0;
        scene(14);
        tick=1; @(negedge clk); tick=0;
        repeat(440) @(negedge clk);
        if(complete!==1 || dac[311:288]!==24'h123456) begin
            $display("FAIL interrupted initial route"); $finish;
        end
        for(n=1;n<=245;n=n+1) begin
            edge_tick(1); repeat(n) @(negedge clk);
            edge_tick(0); repeat(450) @(negedge clk);
            if(complete===0) begin
                // A cancelled job can cost the following tick. Demand recovery.
                edge_tick(0); repeat(450) @(negedge clk);
            end
            if(complete!==1 || dac!==0) begin
                lost=lost+1;
                if(lost==1) $display("STALE first_offset=%0d ready=%b main=%h",n,complete,dac[311:288]);
            end
            checked=checked+1;
        end
        rst=1; repeat(4) @(negedge clk); rst=0;
        scene(13); repeat(3) @(negedge clk);
        if(m.waiting!==0 || m.error!==1) begin
            $display("INVALID accepted incomplete output map");
            lost=lost+1;
        end
        if(lost!=0 || checked!=245) $display("FAIL interrupted checks=%0d errors=%0d",checked,lost);
        else $display("PASS interrupted offsets=245 recovery=1 rows_rejected=13");
        $finish;
    end
endmodule
