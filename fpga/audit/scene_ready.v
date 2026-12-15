// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// A post-strip route can be scheduled on time even if the strip is absent.
// Isolate that prerequisite by varying only the upload mask for each pair.
module tb_scene_ready;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr;
    reg [31:0] data,frame;
    reg [47:0] commands[0:899];
    reg [31:0] config_words[0:758];
    wire [335:0] dac;
    wire [31:0] status;
    wire complete;
    integer test,n,j,t,offset,checks;
    reg [11:0] selected;
    reg [31:0] snapshot,partial;
    always #4 clk=~clk;
    system_mixer dut(clk,rst,tick,wr,addr,data,frame,12'd0,12'hfff,
        {12{24'd65536}},288'd0,1728'd0,1728'd0,72'd0,12'hfff,
        1'b0,1'b0,dac,complete,status);

    initial begin
        $readmemh("commands.hex",commands);
        $readmemh("system.cfg",config_words);
        checks=0;
        for(test=0;test<25;test=test+1) begin
            // Only the required strip, then all but that strip. Last case is raw.
            if(test<12) selected=12'b1<<test;
            else if(test<24) selected=~(12'b1<<(test-12));
            else selected=0;
            offset=test*36;
            rst=1; tick=0; wr=0; addr=0; data=0; frame=0;
            repeat(4) @(negedge clk);
            rst=0; wr=1; addr=1; data={20'd0,selected}; @(negedge clk);
            for(j=0;j<585;j=j+1) begin
                addr=1024+j; data=config_words[j]; @(negedge clk);
            end
            addr=2048; data=0; @(negedge clk);
            for(j=0;j<18;j=j+1) begin
                {addr,data}=commands[offset+j]; @(negedge clk);
            end
            wr=0; repeat(2) @(negedge clk);
            for(n=0;n<=20;n=n+1) begin
                frame=n;
                for(t=0;t<651;t=t+1) begin
                    tick=t==0; wr=0; addr=16'h0100;
                    if(n==1 && t>=8 && t<25) begin
                        wr=1; {addr,data}=commands[offset+18+t-8];
                    end
                    if(n==2 && t==8) begin
                        wr=1; {addr,data}=commands[offset+35];
                    end
                    if(t>=647) addr=16'h0103;
                    if(t>=649) addr=16'h0101;
                    @(negedge clk);
                    if(t==646) snapshot=status;
                    if(t==648) partial=status;
                end
                if(complete!==1 || status!==0 || dac[335:312]!==0 ||
                   snapshot[23:12]!==selected || snapshot[31:24]!==((n<5)?8'd1:8'd2) ||
                   snapshot[11:0]!==((n>=2 && n<5)?12'd7:12'd3) ||
                   (n<5 && dac[311:288]!==24'd65536)) begin
                    $display("FAIL ready id=%0d n=%0d selected=%h status=%h misses=%h left=%h",
                             test,n,selected,snapshot,status,dac[311:288]);
                    $finish;
                end
                checks=checks+1;
            end
            $display("READY id=%0d frame=%0d status=%h misses=%h left=%h partial=%h",
                     test,frame,snapshot,status,dac[311:288],partial);
        end
        $display("PASS scene_ready cases=25 checks=%0d",checks);
        $finish;
    end
endmodule
