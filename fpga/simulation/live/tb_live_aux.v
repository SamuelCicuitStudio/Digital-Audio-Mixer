// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Verify the registered live multiplier and its asynchronous-to-the-frame
// digital veto. A gain or permission change must not leak to another bus.
module tb_live_aux;
    reg clk=0,rst=1,tick=0,wr=0,stop=0;
    reg [15:0] addr=0;
    reg [31:0] data=0;
    reg [287:0] pcm;
    reg [11:0] inputs=0,held=0,changing=0;
    wire [287:0] output_pcm;
    wire [31:0] status;
    integer i,n,want;
    always #4 clk=~clk;
    aux_listen monitor(clk,rst,tick,wr,addr,data,1'b1,stop,inputs,changing,held,pcm,output_pcm,status);
    task put;
        input [15:0] a;
        input [31:0] value;
        begin addr=a; data=value; wr=1; @(negedge clk); wr=0; end
    endtask
    task frame;
        begin tick=1; @(negedge clk); tick=0; repeat(12) @(negedge clk); end
    endtask
    task fail;
        begin $display("FAIL live_aux frame=%0d ch=%0d output=%h",n,i,output_pcm); $finish; end
    endtask
    initial begin
        for(i=0;i<12;i=i+1) pcm[24*i+:24]=i%2 ? -65536 : 65536;
        repeat(6) @(negedge clk); rst=0; frame;
        if(output_pcm!==pcm) fail;
        put('h0b10,4095);
        for(i=0;i<12;i=i+1) put('h0b00+i,'h20000+(i+1)*4096);
        frame;
        if(output_pcm!==0) fail;
        for(i=0;i<12;i=i+1) put('h0b00+i,'h20000+(i+1)*4096);
        frame;
        for(n=1;n<=48;n=n+1) begin
            frame;
            for(i=0;i<12;i=i+1) begin
                want=n*1024<(i+1)*4096 ? n*1024 : (i+1)*4096;
                if(i%2) want=-want;
                if($signed(output_pcm[24*i+:24])!==want) fail;
            end
        end
        pcm[11*24+:24]=-8388608; frame;
        if(output_pcm[11*24+:24]!==24'hc00000) fail;
        held[2]=1; changing[3]=1; inputs[4]=1; @(negedge clk);
        if(output_pcm[48+:72]!==0 || output_pcm[23:0]!==4096) fail;
        put('h0b10,1); @(negedge clk);
        if(output_pcm[287:24]!==0 || output_pcm[23:0]!==4096) fail;
        repeat(128) frame;
        if(output_pcm!==0) fail;
        put('h0b10,1); frame;
        if(output_pcm!==0) fail;
        put('h0b00,'h30000); frame; frame;
        if(output_pcm[23:0]!==1024) fail;
        stop=1; #1; if(output_pcm!==0) fail;
        $display("PASS live_aux channels=12 gain_steps=48 lease=128 veto=1 limit=4194304");
        $finish;
    end
endmodule
