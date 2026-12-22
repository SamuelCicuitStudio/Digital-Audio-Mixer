// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module fx3_pcm_tb;
    reg clk=0,pclk=0,reset=1,tick=0,grant=0,online=0,rd=0,strobe=0;
    reg core_run=1, gpif_run=1;
    always #4 if(core_run) clk=~clk;
    always #10.1 if(gpif_run) pclk=~pclk;
    reg [15:0] data;
    tri [15:0] dq;
    assign dq=!rd && strobe ? data : 16'bz;
    reg [287:0] capture;
    wire [287:0] playback;
    wire valid,ready,enabled,lost;
    wire [5:0] level;
    reg [47:0] main_pair;
    fx3_pcm dut(clk,reset,tick,grant,capture,main_pair,playback,valid,pclk,online,rd,strobe,ready,dq,enabled,level,lost);
    task frame;
        begin @(negedge clk);tick=1;@(negedge clk);tick=0; end
    endtask
    integer i,j,trace;
    reg [1023:0] path;
    reg [383:0] src,dst;
    reg [287:0] expected;
    initial begin #1000000; $fatal(1,"timeout"); end
    initial begin
        if($value$plusargs("trace=%s",path)) begin
            trace=$fopen(path,"wb");
            if(!trace) $fatal(1,"Cannot open GPIF trace");
        end
        repeat(5) @(negedge clk);
        reset=0;online=1;grant=1;
        wait(ready);
        for(j=0;j<96;j=j+1) begin
            for(i=0;i<12;i=i+1) begin
                capture[i*24+:24]=$random;
                expected[i*24+:24]=$random;
                src[i*32+:32]={expected[i*24+:24],8'd0};
                dst[i*32+:32]={capture[i*24+:24],8'd0};
            end
            dst[7:0]=j;
            dst[135:128]=1;
            dst[167:160]=8'hb3;
            main_pair=48'habcdef123400+j;
            for(i=0;i<6;i=i+1) dst[(6+i)*32+:8]=main_pair[i*8+:8];
            for(i=0;i<24;i=i+1) begin
                @(negedge pclk);
                if(i==7) begin strobe=0; repeat(3) @(negedge pclk); end
                if(!ready) $fatal(1,"write blocked");
                data=src[i*16+:16]; strobe=1;
            end
            @(negedge pclk); strobe=0;
            wait(level==1);repeat(2) @(posedge clk);frame;
            if(!valid || playback!==expected) $fatal(1,"playback ordering");
            @(negedge pclk);rd=1;
            repeat(2) @(negedge pclk);
            while(!ready) @(negedge pclk);
            for(i=0;i<24;i=i+1) begin
                if(i==11) begin
                    strobe=0;
                    repeat(4) begin
                        @(negedge pclk);
                        if(!ready || dq!==dst[i*16+:16]) $fatal(1,"stalled read changed");
                    end
                end
                if(!ready || dq!==dst[i*16+:16]) $fatal(1,"capture ordering");
                if(trace) $fwrite(trace,"%c%c",dq[7:0],dq[15:8]);
                strobe=1;@(negedge pclk);
            end
            strobe=0;rd=0;repeat(2) @(negedge pclk);
        end
        // Back-to-back frames with STROBE continuously asserted. An idle
        // refill cycle must drive no stale word or consume the next frame.
        main_pair=0;
        capture={12{24'habcdef}};frame;
        capture={12{24'h123456}};frame;
        @(negedge pclk);rd=1;
        repeat(2) @(negedge pclk);
        strobe=1;
        for(j=0;j<2;j=j+1) begin
            dst=j ? {12{32'h12345600}} : {12{32'habcdef00}};
            dst[7:0]=96+j;
            dst[167:160]=8'hb3;
            while(!ready) begin
                if(dq!==16'bz) $fatal(1,"stale word during refill");
                @(negedge pclk);
            end
            for(i=0;i<24;i=i+1) begin
                if(!ready || dq!==dst[i*16+:16]) $fatal(1,"queued read ordering");
                @(negedge pclk);
            end
        end
        strobe=0;rd=0;repeat(2) @(negedge pclk);
        strobe=1; repeat(7) @(negedge pclk); strobe=0;
        online=0; #1;
        if(enabled || ready || valid || dq!==16'bz) $fatal(1,"detach");
        online=1; wait(ready);
        frame;
        if(valid || playback!==0) $fatal(1,"underflow");
        repeat(32) frame;
        if(!lost) $fatal(1,"overflow");
        grant=0; #1;
        if(enabled || ready || lost) $fatal(1,"revoke");
        // Both reset domains must clear without clocks, even in the middle
        // of a driven read. Neither may rearm on the PCLK alone.
        grant=1;
        wait(ready);
        frame;
        @(negedge pclk); rd=1;
        wait(dq!==16'bz);
        @(negedge pclk); gpif_run=0;
        @(negedge clk); core_run=0;
        online=0; #1;
        if(enabled || ready || valid || dq!==16'bz || !dut.pr || !dut.cr)
            $fatal(1,"detach with both clocks stopped");
        rd=0; online=1; gpif_run=1;
        repeat(6) @(negedge pclk);
        if(enabled || ready || !dut.pr) $fatal(1,"PCLK-only restart");
        core_run=1;
        wait(ready);
        @(negedge pclk); gpif_run=0;
        grant=0; #1;
        if(enabled || ready || !dut.pr || dq!==16'bz) $fatal(1,"revoke without PCLK");
        grant=1;
        repeat(5) @(negedge clk);
        if(ready || !dut.pr) $fatal(1,"core-only restart");
        gpif_run=1;
        wait(ready);
        if(level || valid || lost) $fatal(1,"stale state after restart");
        if(trace) $fclose(trace);
        $display("PASS FX3 96 duplex frames, stalls, wrap, detach, underflow, overflow and revoke");
        $finish;
    end
endmodule
