// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Simulate a second destination beside the normal system bench. Do not
// replace the reference DAC, suspend its checks or drive any of its nets.
module tb_main_pipeline;
    tb_system host();
    wire clk=host.clk;
    wire rst=host.rst;
    wire tick=host.tick;
    wire mute=host.mute;
    wire [15:0] addr=host.addr;
    wire [47:0] sum=host.dut.outputs[335:288];
    wire start=tick && host.complete && !mute;
    wire load=host.wr && addr>=1024 && addr<1609;
    wire swap=host.wr && addr==2048;
    reg [31:0] bank[0:1754];
    initial $readmemh("bank.hex",bank);
    wire [31:0] control=load ? bank[host.rate*585+{22'd0,addr[9:0]}] : 0;
    wire signed [23:0] left,right;
    wire [16:0] gain;
    wire ready,configured,pending,fault,valid,overflow;
    main_pair pair(clk,rst,start,1'b0,sum[23:0],sum[47:24],load,swap,addr[9:0],control,
        ready,configured,pending,fault,valid,overflow,left,right,gain);

    reg [47:0] staged;
    reg fresh;
    reg [31:0] in_tag,staged_tag;
    // Count interface events independently of the host stimulus loops.
    reg [31:0] sample_number,elapsed;
    wire [47:0] proposed_main=fresh && !mute && host.complete ? staged : 0;
    always @(posedge clk) begin
        if (rst || mute) begin
            sample_number<=0; elapsed<=0;
            fresh<=0;
            staged<=0;
            if (mute && !rst) begin
                if (sample_number!=20 || host.frames!=20*(host.rate+1) || host.worst!=616)
                    $display("ERROR frame count %d / %d peak %d",sample_number,host.frames,host.worst);
                $display("INHIBIT %0d %h",host.rate,proposed_main);
            end
        end else begin
            elapsed<=elapsed+1;
            if (tick) begin
                elapsed<=0; sample_number<=sample_number+1;
                if ((sample_number>0 && !start) || (start && (!ready || !configured || pending)))
                    $display("ERROR handoff %d %d",host.rate,sample_number);
                if (sample_number>1) begin
                    if (!fresh || staged_tag!==sample_number-2) $display("ERROR stale sample");
                    $display("PUBLISH %0d %0d %h",host.rate,sample_number,proposed_main);
                end else if (proposed_main!==0) $display("ERROR premature output");
                fresh<=0;
                in_tag<=sample_number-1;
            end
            if (valid) begin
                if (fresh || tick || fault || elapsed!=199) $display("ERROR timing or state");
                staged<={right,left};
                staged_tag<=in_tag;
                fresh<=1;
                $display("RESULT %0d %0d %0d %h %h %h %b",host.rate,in_tag,elapsed+1,left,right,gain,overflow);
            end
        end
    end
endmodule
