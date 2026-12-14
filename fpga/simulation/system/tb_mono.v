// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_mono;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr;
    reg [31:0] data,tag,digest,job;
    reg [287:0] inputs[0:287],outputs[0:287];
    reg [203:0] gains[0:287];
    reg [31:0] config_words[0:28079];
    reg [287:0] pcm;
    wire [335:0] dac;
    wire complete;
    wire [31:0] status;
    integer rate,n,i,j,t,base,k,edit,changes;
    always #4 clk=~clk;
    system_mixer dut(clk,rst,tick,wr,addr,data,tag,12'd0,12'hfff,
        pcm,288'd0,1728'd0,1728'd0,72'd0,12'hfff,1'b0,1'b0,dac,complete,status);
    task fail;
        begin
            $display("FAIL mono r=%0d n=%0d t=%0d ready=%h live=%h pending=%h error=%b gain=%h expected=%h",
                rate,n,t,dut.ready,dut.live,dut.pending,dut.error,dut.gain,gains[k]);
            $display("actual=%h want=%h",dut.wet,outputs[k]);
            $finish;
        end
    endtask
    task put;
        input [15:0] address;
        input [31:0] word_in;
        begin
            wr=1; addr=address; data=word_in;
            @(negedge clk); wr=0;
        end
    endtask
    initial begin
        $readmemh("mono.cfg",config_words);
        $readmemh("mono.in",inputs);
        $readmemh("mono.out",outputs);
        $readmemh("mono.gain",gains);
        changes=0;
        for(rate=0;rate<3;rate=rate+1) begin
            rst=1; repeat(3) @(negedge clk); rst=0;
            base=rate*16*585;
            for(i=0;i<12;i=i+1) begin
                put(1,1<<i);
                for(j=0;j<585;j=j+1) put(1024+j,config_words[base+i*585+j]);
                put(2048,0);
            end
            put(1,1);
            put(2304,0);
            digest=32'h42545901;
            for(i=0;i<14;i=i+1) begin
                job=32'h04008000 | ((12+(i%12))<<18);
                put(2305,job);
                digest={digest[26:0],digest[31:27]}^job;
            end
            put(2306,digest);
            for(n=0;n<96;n=n+1) begin
                k=96*rate+n; pcm=inputs[k]; tag=n;
                edit=n>=32 && n<=44 && n%4==0;
                for(t=0;t<651;t=t+1) begin
                    tick=t==0;
                    wr=edit && t>0 && t<=586;
                    if(wr && t<=585) begin
                        addr=1023+t;
                        data=config_words[base+(12+(n-32)/4)*585+t-1];
                    end
                    if(wr && t==586) begin
                        addr=2049; data=0; changes=changes+1;
                    end
                    @(negedge clk);
                    if(dut.error || dut.misses) fail;
                    if(t==201 && dut.done!==12'hfff) fail;
                    if(t==225 && (dut.live!==12'hfff || dut.wet!==outputs[k] ||
                        dut.gain!==gains[k] || dut.gain[33:17]!==17'd32768)) fail;
                end
                if(!complete || dac[335:288]!==outputs[k][47:0] || dac[287:0]!==0) fail;
            end
        end
        $display("PASS mono channels=12 bands=8 rates=3 samples=3456 live_edits=%0d isolated=1 clocks=199",changes);
        $finish;
    end
endmodule
