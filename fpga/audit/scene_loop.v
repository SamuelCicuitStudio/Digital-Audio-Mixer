// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Negative control only. Force two individually admissible tables into a
// transition the reference supervisor rejects. The return is one digital
// sample per direction. No physical connector or host is involved.
module tb_scene_loop;
    reg clk=0,rst=1,tick=0;
    reg [1:0] wr;
    reg [15:0] address;
    reg [31:0] data;
    reg [47:0] words[0:75];
    reg [47:0] held;
    reg [31:0] flags[0:1],clip[0:1];
    reg [31:0] frame;
    wire [335:0] dac[0:1];
    wire [31:0] status[0:1];
    wire [1:0] complete;
    integer n,t,j,u,cables,delivery,checks;
    always #4 clk=~clk;
    genvar g;
    generate for(g=0;g<2;g=g+1) begin: units
        // Source 1 is a constant. Source 2 is silent. Source 0 is the return.
        wire [23:0] returned=cables[g] ? held[24*(1-g)+:24] : 24'd0;
        system_mixer dut(clk,rst,tick,wr[g],address,data,frame,
            12'd0,12'd7,{240'd0,24'd65536,returned},288'd0,1728'd0,1728'd0,
            72'd0,12'd7,1'b0,1'b0,dac[g],complete[g],status[g]);
    end endgenerate
    initial begin
        $readmemh("words.hex",words);
        checks=0;
        for(cables=0;cables<4;cables=cables+1)
        for(delivery=0;delivery<4;delivery=delivery+1) begin
            rst=1; tick=0; wr=0; frame=0;
            held=0; address=0; data=0;
            repeat(4) @(negedge clk);
            rst=0;
            // One write per cycle, as on a shared configuration bus.
            for(u=0;u<2;u=u+1) for(j=0;j<19;j=j+1) begin
                wr=2'd1<<u; {address,data}=words[38*u+j];
                @(negedge clk);
            end
            wr=0; repeat(2) @(negedge clk);
            for(n=0;n<36;n=n+1) begin
                frame=n;
                for(t=0;t<651;t=t+1) begin
                    tick=t==0; wr=0;
                    address=(t<645) ? 16'h0100 : (t<648) ? 16'h0102 : 16'h0101;
                    if(n==1 && t>=8 && t<44) begin
                        wr=(t<26) ? 2'd1 : 2'd2;
                        {address,data}=words[(t<26) ? 19+t-8 : 57+t-26];
                    end
                    if(n==2 && (t==8 || t==9)) begin
                        wr=delivery[1:0] & ((t==8) ? 2'd1 : 2'd2);
                        {address,data}=words[(t==8) ? 37 : 75];
                    end
                    @(negedge clk);
                    for(u=0;u<2;u=u+1) begin
                        if(t==644) flags[u]=status[u];
                        if(t==647) clip[u]=status[u];
                    end
                end
                for(u=0;u<2;u=u+1) begin
                    if(complete[u]!==1 || status[u]!==0 || dac[u][335:312]!==0 ||
                       dac[u][287:0]!==0 || flags[u][23:0]!==((delivery[u] && n>=2 && n<5)?24'd7:24'd3) ||
                       flags[u][31:24]!==((delivery[u] && n>=5)?8'd2:8'd1)) begin
                        $display("FAIL loop cables=%0d commit=%0d n=%0d u=%0d flags=%h misses=%h",
                                 cables,delivery,n,u,flags[u],status[u]);
                        $finish;
                    end
                    held[24*u+:24]=dac[u][311:288];
                    checks=checks+1;
                end
                $display("PAIR %0d %0d %0d %h %h %h %h",cables,delivery,n,held[23:0],held[47:24],clip[0],clip[1]);
            end
        end
        $display("PASS loop cases=16 pairs=576 checks=%0d",checks);
        $finish;
    end
endmodule
