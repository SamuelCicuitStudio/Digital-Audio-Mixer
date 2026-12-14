// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_guard;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr;
    reg [31:0] data,tag=0,digest;
    reg [11:0] validity=1;
    reg [23:0] adc=24'hfedcba;
    wire [335:0] dac;
    wire complete;
    wire [31:0] status;
    integer i;
    always #4 clk=~clk;
    system_mixer mixer(clk,rst,tick,wr,addr,data,tag,12'd0,12'd1,
        {264'b0,adc},288'b0,1728'b0,1728'b0,72'b0,validity,1'b0,1'b0,
        dac,complete,status);
    task fail;
        begin
            $display("peak=%h tag=%d",mixer.held_peak,mixer.snapshot);
            $display("FAIL guard frame=%0d ready=%b dac=%h misses=%0d partials=%0d",tag,complete,dac[311:288],mixer.misses,mixer.partials);
            $finish;
        end
    endtask
    task begin_frame;
        input [31:0] number;
        begin
            // Match the registered tag in betty_system. The meter samples
            // the previously published frame on the leading tick edge.
            tick=1; @(negedge clk); tick=0; tag=number;
            if(complete!==0) fail;
        end
    endtask
    initial begin
        repeat(4) @(negedge clk); rst=0;
        wr=1; addr=2304; data=0; @(negedge clk);
        digest=32'h42545901;
        for(i=0;i<14;i=i+1) begin
            addr=2305; data=32'h04008000;
            digest={digest[26:0],digest[31:27]}^data;
            @(negedge clk);
        end
        addr=2306; data=digest; @(negedge clk); wr=0;
        begin_frame(0); repeat(400) @(negedge clk);
        if(!complete || dac[311:288]!==adc || dac[23:0]!==0) fail;
        begin_frame(1); repeat(270) @(negedge clk);
        if(!mixer.busy) fail;
        begin_frame(2);
        repeat(450) begin @(negedge clk); if(complete) fail; end
        if(mixer.misses!==1) fail;
        adc=24'h4567; validity=0;
        begin_frame(3); repeat(400) @(negedge clk);
        if(!complete || dac!==0 || mixer.partials!==14) fail;
        validity=1;
        for(i=4;i<70;i=i+1) begin
            begin_frame(i); repeat(400) @(negedge clk);
            if(!complete || dac[311:288]!==adc || dac[23:0]!==0) fail;
        end
        // Tag zero has magnitude 0x12346. Tags 1 and 2 did not publish.
        // The first 64 valid tags are therefore 0 and 3 through 65.
        if(mixer.held_peak!==24'h012346 || mixer.snapshot!==65 || mixer.misses!==2) fail;
        if(!mixer.bank_ready || mixer.meter_published!==65 || mixer.meter_missed!=0) fail;
        // Raw and Main L have the old largest negative sample. FLEX 1
        // and the unconfigured processed path must read zero.
        addr=16'h0300; @(negedge clk); if(status!==32'h12346) fail;
        addr=16'h030c; @(negedge clk); if(status!==0) fail;
        addr=16'h0324; @(negedge clk); if(status!==0) fail;
        addr=16'h0330; @(negedge clk); if(status!==32'h12346) fail;
        begin_frame(70); repeat(300) @(negedge clk);
        rst=1; repeat(2) @(negedge clk); rst=0;
        repeat(400) @(negedge clk);
        if(complete || mixer.configured || mixer.misses!==0) fail;
        $display("PASS guard misses=2 unavailable=14 recovery=1 snapshot=65 reset=1");
        $finish;
    end
endmodule
