// SPDX-License-Identifier: MIT
// Clock-level PHY contract only. No electrical timing or memory macros.
`timescale 1ns/1ps
module burst_trial #(parameter WORDS=32)(output reg passed);
    reg clk=0, rst=1, request=0, wr=0, up=1, rx=0, id=0;
    reg [21:0] address;
    reg [16*WORDS-1:0] data, pattern;
    reg [15:0] word_in;
    wire ready,done,error,cs_n,run,drive,mdrive;
    wire [16*WORDS-1:0] result;
    wire [15:0] dq;
    wire [1:0] mask;
    reg [47:0] ca;
    integer cycle=0,i,t0,low=0,max_low=0,read_clocks,write_clocks;
    always #5 clk=~clk;
    always @(posedge clk) begin
        cycle=cycle+1;
        if (cs_n) low=0;
        else low=low+1;
        if (low>max_low) max_low=low;
    end
    betty_hyperram #(.WORDS(WORDS)) dut(clk,rst,up,request,ready,wr,id,address,data,2'b11,
        done,error,result,cs_n,run,drive,dq,mdrive,mask,1'b1,rx,word_in);

    task verify;
        input ok;
        input [255:0] msg;
        begin
            if(ok!==1'b1) begin
                $display("FAIL %s words=%0d cycle=%0d",msg,WORDS,cycle);
                $finish;
            end
        end
    endtask
    task issue;
        input write;
        input [21:0] addr;
        begin
            while(!ready) @(negedge clk);
            t0=cycle;
            wr=write;
            address=addr;
            data=pattern;
            request=1;
            @(negedge clk);
            request=0;
            data=0;
            verify(!cs_n && !run,"select");
            repeat(3) begin
                @(negedge clk);
                verify(run && drive && !mdrive,"command");
                ca={ca[31:0],dq};
            end
            verify(ca[47:45]=={!write,id,1'b1},"direction");
            if(!id) verify({ca[34:16],ca[2:0]}==addr,"address");
            repeat(13) begin
                @(negedge clk);
                verify(run && !drive && !done,"wait");
            end
            @(negedge clk);
        end
    endtask
    task recover;
        begin
            verify(done && !error && !run && !cs_n,"completion");
            @(negedge clk);
            verify(!done && cs_n && !ready,"recovery");
            while(!ready) @(negedge clk);
        end
    endtask
    initial begin
        passed=0;
        repeat(4) @(negedge clk);
        rst=0;
        for(i=0;i<WORDS;i=i+1) pattern[i*16 +:16]=16'h5000+i*91;
        issue(1,22'h3fffff-(WORDS-1));
        for(i=0;i<WORDS;i=i+1) begin
            verify(run && drive && mdrive && mask==0 && !done,"write enable");
            verify(dq==pattern[i*16 +:16],"write data");
            @(negedge clk);
        end
        recover;
        write_clocks=cycle-t0;
        issue(0,0);
        repeat(7) begin
            verify(!drive && !mdrive && run && !done,"latest first strobe");
            @(negedge clk);
        end
        rx=1;
        for(i=0;i<WORDS;i=i+1) begin
            verify(!drive && !mdrive && run && !done,"read enable");
            word_in=pattern[i*16 +:16];
            @(negedge clk);
        end
        rx=0;
        verify(result==pattern,"assembled result");
        recover;
        read_clocks=cycle-t0;
        verify(read_clocks<=WORDS+36 && write_clocks<=WORDS+36,"slot reservation");
        verify(max_low<200,"CS bound even at 50 MHz");
        if (WORDS>1) begin
            address=1;
            request=1;
            @(negedge clk);
            request=0;
            verify(done && error && cs_n,"misaligned access");
            issue(0,0);
            rx=1;
            @(negedge clk);
            rx=0;
            @(negedge clk);
            verify(done && error && result==0,"broken burst");
        end
        issue(0,0);
        repeat(8) @(negedge clk);
        verify(done && error && result==0,"first word timeout");
        issue(1,0);
        up=0;
        @(negedge clk);
        verify(done && error && cs_n && !drive && !mdrive,"PHY abort");
        up=1;
        id=1;
        issue(0,0);
        rx=1;
        word_in=16'h0c81;
        @(negedge clk);
        verify(result==16'h0c81 && done && !error,"single ID word");
        $display("SERVICE bytes=%0d write=%0d read=%0d max_cs=%0d",2*WORDS,write_clocks,read_clocks,max_low);
        passed=1;
    end
endmodule

module tb_burst;
    wire a,b,c;
    burst_trial #(1) word_test(a);
    burst_trial #(32) short_test(b);
    burst_trial #(64) long_test(c);
    initial begin
        #30000;
        if ({a,b,c}===3'b111) $display("PASS three PHY-side transfer lengths");
        else $display("FAIL stalled");
        $finish;
    end
endmodule
