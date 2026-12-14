// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Apply the operator default to the existing guard. No simulated analog permit.
module tb_boot_profile;
    reg clk=0, rst=1, tick=0, request=0;
    reg [31:0] data=0;
    wire [11:0] inputs,changed;
    wire [1:0] rate;
    wire linked,started;
    wire [5:0] level;
    wire [31:0] transaction,summary;
    integer k,m;
    reg [2:0] profile;
    always #4 clk=~clk;
    flex_guard dut(clk,rst,tick,request,1'b0,data,inputs,rate,linked,started,
                   changed,level,transaction,summary);

    task check;
        input ok;
        begin
            if(ok!==1'b1) begin
                $display("FAIL case=%0d state=%h summary=%h",k,transaction,summary);
                $finish;
            end
        end
    endtask
    task restart;
        begin
            rst=1; tick=0; request=0;
            repeat(2) @(negedge clk);
            rst=0;
            check(!started && !linked && rate==1 && inputs==12'h03f);
        end
    endtask

    initial begin
        for(k=0;k<6;k=k+1) begin
            restart;
            profile=k[2:0]+(k>=3 ? 3'd1 : 3'd0);
            data={11'd0,profile,6'd0,12'h0ff};
            request=1; @(negedge clk); request=0;
            check(!started && changed==0 && {linked,rate}==profile);
            check(summary=={8'd0,1'b0,profile,6'd32,2'b0,12'h0ff});
            tick=1; @(negedge clk); tick=0;
            check(started && inputs==12'h0ff && transaction[26:24]==0);
            check(summary=={8'd0,1'b1,profile,6'd32,2'b0,12'h0ff});
        end
        // Sweep saved direction masks with variable supervisor readiness.
        // The logic clock runs. No sample tick is issued while waiting.
        for(k=0;k<6;k=k+1) begin
            profile=k[2:0]+(k>=3 ? 3'd1 : 3'd0);
            for(m=0;m<4096;m=m+1) begin
                restart;
                repeat(m % 32) @(negedge clk);
                check(!started && inputs==12'h03f);
                data={11'd0,profile,6'd0,m[11:0]};
                request=1; @(negedge clk); request=0;
                check(summary=={8'd0,1'b0,profile,6'd32,2'b0,m[11:0]});
                tick=1; @(negedge clk); tick=0;
                check(summary=={8'd0,1'b1,profile,6'd32,2'b0,m[11:0]});
                check(changed==0 && inputs==m[11:0] && transaction[26:24]==0);
            end
        end
        // A write at the first tick is already live. Never bypass the ramp.
        restart;
        data=32'h000400ff;
        request=1; tick=1; @(negedge clk); request=0;
        check(started && inputs==12'h03f && changed==12'h0c0 && transaction[26:24]==1);
        repeat(40) @(negedge clk);
        check(level==0 && inputs==12'h03f && transaction[26:24]==3);
        // A late rate and group change is refused without changing the patch.
        restart;
        data=32'h001000ff;
        request=1; tick=1; @(negedge clk); request=0; tick=0;
        check(started && inputs==12'h03f && !linked && rate==1);
        check(transaction[26:24]==0 && summary[31:24]==1);
        $display("PASS 6 cold 8/4 profiles, late same-profile mute, late mode rejection, 24576 saved masks");
        $finish;
    end
endmodule
