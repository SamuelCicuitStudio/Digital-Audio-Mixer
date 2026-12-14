// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise every subset of a six-board release. Control transport faults
// are injected after successful staging. This is the real mixer module.
module tb_scene_commit;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [5:0] enabled;
    reg [15:0] addr;
    reg [31:0] data,frame;
    reg [47:0] commands[0:179];
    reg [31:0] config_words[0:758];
    wire [335:0] dac[0:5];
    wire [31:0] status[0:5];
    wire [5:0] complete;
    integer mask,n,t,u,j,step,checks,loaded;
    reg [31:0] post[0:5];
    reg [23:0] expected;
    always #4 clk=~clk;
    genvar g;
    generate for(g=0;g<6;g=g+1) begin: boxes
        localparam [23:0] SAMPLE=(g+1)*65536;
        system_mixer mix(clk,rst,tick,wr && enabled[g],addr,data,frame,
            12'd0,12'hfff,{264'd0,SAMPLE},288'd0,1728'd0,1728'd0,
            72'd0,12'hfff,1'b0,1'b0,dac[g],complete[g],status[g]);
    end endgenerate
    task fail;
        begin
            $display("FAIL commit mask=%0d n=%0d frame=%h t=%0d u=%0d flags=%h sample=%h wanted=%h complete=%b",
                mask,n,frame,t,u,status[u],dac[u][311:288],expected,complete);
            $finish;
        end
    endtask
    initial begin
        $readmemh("commands.hex",commands);
        $readmemh("system.cfg",config_words);
        checks=0;
        for(mask=0;mask<64;mask=mask+1) begin
            rst=1; tick=0; wr=0; enabled=63; addr=0; data=0; frame=32'hfffffffc;
            repeat(4) @(negedge clk);
            rst=0;
            for(j=0;j<585;j=j+1) begin
                addr=1024+j; data=config_words[j]; wr=1; @(negedge clk);
            end
            addr=2048; data=0; @(negedge clk);
            for(j=0;j<90;j=j+1) begin
                {addr,data}=commands[j]; @(negedge clk);
            end
            wr=0; repeat(2) @(negedge clk);
            for(n=0;n<22;n=n+1) begin
                frame=32'hfffffffc+n;
                for(t=0;t<651;t=t+1) begin
                    tick=t==0; wr=0; addr=16'h0100; enabled=63;
                    // These are the controller's actual 16-bit addresses and
                    // 32-bit values. Deliver all shadow writes before release.
                    if(n==1 && t>=8 && t<97) begin
                        wr=1; {addr,data}=commands[90+t-8];
                    end
                    if(n==2 && t==8) begin
                        wr=1; enabled=mask[5:0]; {addr,data}=commands[179];
                    end
                    if(t>=647) addr=16'h0101;
                    @(negedge clk);
                    if(t==646) for(u=0;u<6;u=u+1) post[u]=status[u];
                end
                for(u=0;u<6;u=u+1) begin
                    loaded=(mask>>u)&1;
                    step=(!loaded || n<5) ? 0 : (n<20 ? n-4 : 16);
                    expected=(u+1)*(65536-8192*step);
                    if(complete[u]!==1 || status[u]!==0 || post[u][4:0]!==
                        ((loaded && n>=2 && n<5) ? 5'd7 : 5'd3) ||
                        post[u][31:24]!==((loaded && n>=5) ? 8'd2 : 8'd1) ||
                        dac[u][311:288]!==expected || dac[u][335:312]!==0) fail;
                    if(n==20)
                        $display("ACK mask=%0d unit=%0d sample=%h status=%h misses=%h",
                            mask,u,frame,post[u],status[u]);
                    checks=checks+1;
                end
            end
        end
        $display("PASS scene masks=64 reports=384 checks=%0d",checks);
        $finish;
    end
endmodule
