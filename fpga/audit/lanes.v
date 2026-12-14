// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_lanes;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr;
    reg [31:0] data,frame,digest,word;
    reg [11:0] bypass;
    reg [287:0] adc;
    wire [335:0] dac;
    wire complete;
    wire [31:0] status;
    reg [287:0] target;
    reg [203:0] gains;
    reg [31:0] cfg[0:21059];
    integer rate,source,i,j,n,t,inp,rc,cycles,compared,zeros,first;
    always #4 clk=~clk;
    reg w;
    reg [15:0] a;
    reg [31:0] d;
    always @(posedge clk)begin w<=wr && !rst; a<=addr; d<=data;end
    system_mixer dut(clk,rst,tick,w,a,d,frame,bypass,12'hfff,adc,288'd0,1728'd0,1728'd0,
        72'd0,12'hfff,1'b0,1'b0,dac,complete,status);
    task fail;
        begin
            $display("FAIL lanes rate=%0d source=%0d n=%0d t=%0d live=%h error=%b complete=%b applied=%0d",
                rate,source,n,t,dut.live,dut.error,complete,dut.applied);
            $display("expect %h wet %h routed %h gain %h vs %h",target,dut.wet,dut.outputs[335:48],gains,dut.gain);
            $finish;
        end
    endtask
    task put;
        input [15:0] regno;
        input [31:0] value;
        begin addr=regno;data=value;wr=1;@(negedge clk);wr=0;end
    endtask
    task program_scene;
        begin
            for(i=0;i<12;i=i+1)begin
                put(1,1<<i);
                for(j=0;j<585;j=j+1)put(1024+j,cfg[(rate*12+i)*585+j]);
                put(2048,0);
            end
            put(2304,0);digest=32'h42545901;
            for(j=0;j<86;j=j+1)begin
                if(j<72)word=((12+j/2%12)<<18)|(j%2==0?4096:258048);
                else word=32'h04008000|((j<74?12+(j-72):12+(j-74))<<18);
                put(2305,word);
                digest={digest[26:0],digest[31:27]}^word;
            end
            put(2306,digest);
            repeat(4) @(negedge clk);
        end
    endtask
    initial begin
        $readmemh("lanes.hex",cfg);
        inp=$fopen("samples.hex","r");
        compared=0;zeros=0;
        for(rate=0;rate<3;rate=rate+1)begin
            cycles=125000000/(48000<<rate);
            for(source=0;source<13;source=source+1)begin
                rst=1;tick=0;wr=0;frame=0;adc=0;bypass=0;
                repeat(5) @(negedge clk);rst=0;
                program_scene;
                for(n=0;n<(source<12?16:512);n=n+1)begin
                    rc=$fscanf(inp,"%h%h%h%h",adc,bypass,target,gains);
                    if(rc!=4)fail;
                    first=-1;frame=n;
                    for(t=0;t<cycles;t=t+1)begin
                        tick=t==0;
                        @(negedge clk);
                        if(complete && first<0)first=t+1;
                        if(dut.done!=0 && dut.done!==12'hfff)fail;
                    end
                    if(dut.error!==0 || complete!==1 || dut.misses!==0 || dut.live!==4095 ||
                       dut.wet!==target || dut.gain!==gains || dut.outputs[335:48]!==target ||
                       dac[335:288]!==target[47:0] || dac[287:0]!==0 || first!=432)fail;
                    compared=compared+12;
                    for(j=0;j<12;j=j+1)begin
                        if(source!=12 && j!=source)begin
                            if(dut.wet[24*j+:24]!==0)fail;
                            zeros=zeros+1;
                        end
                    end
                end
            end
            $display("LANES rate=%0d scenes=13 rows=14 terms=86 completed=%0d",48000<<rate,first);
        end
        if(compared!=25344 || zeros!=6336)fail;
        else $display("PASS lanes checks=%0d silent=%0d profiles=36",compared,zeros);
        $finish;
    end
endmodule
