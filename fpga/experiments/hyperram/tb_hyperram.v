// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
// Drive a word-wide PHY model at the opposite clock edge. Check the
// transferred bits, not internal DUT state or its packing expression.
module tb_hyperram;
    parameter FIXED=1;
    reg clk=0, rst=1, valid=0, write=0, id=0, extra=0, rx_valid=0, up=1;
    reg [21:0] addr=0;
    reg [15:0] data=0, rx_word=0, cell_word=0;
    reg [1:0] en=0;
    wire ready,done,error,cs_n,run,drive,m_drive;
    wire [15:0] result,tx;
    wire [1:0] mask;
    integer n,cycles=0,ops=0;
    reg [47:0] cmd;
    always #5 clk=~clk;
    always @(posedge clk) begin
        cycles=cycles+1;
        if (cycles>30000) begin $display("FAIL watchdog"); $finish; end
    end
    betty_hyperram #(.FIXED(FIXED)) dut(clk,rst,up,valid,ready,write,id,addr,data,en,
        done,error,result,cs_n,run,drive,tx,m_drive,mask,extra,rx_valid,rx_word);
    task check;
        input cond;
        input [255:0] reason;
        begin
            if (cond!==1'b1) begin
                $display("FAIL %s cycle=%d op=%d",reason,cycles,ops); $finish;
            end
        end
    endtask
    task transaction;
        input wr,read_id;
        input [21:0] a;
        input [15:0] d;
        input [1:0] enables;
        input double_time,no_response;
        integer beat;
        begin
            while (!ready) @(negedge clk);
            write=wr; id=read_id; addr=a; data=d; en=enables; extra=double_time; valid=1;
            @(negedge clk);
            valid=0; addr=~a; data=~d; en=~enables;
            check(!cs_n && !run && !drive && !ready,"setup");
            for (beat=0;beat<3;beat=beat+1) begin
                @(negedge clk);
                check(run && drive && !m_drive && !done,"CA direction");
                cmd[47:16]=cmd[31:0]; cmd[15:0]=tx;
            end
            if (read_id) check(cmd==48'he00000000000,"ID0 address");
            else begin
                check(cmd[47]==!wr && cmd[46:45]==1 && cmd[44:35]==0,"control");
                check(cmd[34:16]*8+cmd[2:0]==a && cmd[15:3]==0,"word address");
            end
            for (beat=3;beat<(FIXED||double_time?16:9);beat=beat+1) begin
                @(negedge clk);
                extra=~double_time;
                check(!drive && run && !done && (!m_drive || wr),"turnaround");
            end
            @(negedge clk);
            if (wr) begin
                check(run && drive && m_drive && mask==~enables && tx==d,"write slot");
                if (!mask[1]) cell_word[15:8]=tx[15:8];
                if (!mask[0]) cell_word[7:0]=tx[7:0];
                @(negedge clk);
            end else begin
                for (beat=0;beat<(no_response?8:3);beat=beat+1) begin
                    check(run && !drive && !m_drive && !done,"read capture");
                    rx_valid=(beat==2 && !no_response);
                    rx_word=read_id?16'h0c81:cell_word;
                    @(negedge clk);
                    rx_valid=0;
                end
                check(result==(no_response?16'd0:rx_word),"read result");
            end
            check(done && error==no_response && !run && !drive && !m_drive,"completion");
            @(negedge clk);
            check(cs_n && !done && !ready,"recovery");
            ops=ops+1;
        end
    endtask
    initial begin
        repeat (3) @(negedge clk);
        rst=0;
        transaction(0,1,0,0,0,1,0);
        transaction(1,0,0,16'h1234,3,0,0);
        transaction(1,0,0,16'habcd,1,1,0);
        check(cell_word==16'h12cd,"low byte");
        transaction(1,0,0,16'habcd,2,0,0);
        transaction(1,0,0,0,0,0,0);
        check(cell_word==16'habcd,"high and masked");
        for(n=0;n<22;n=n+1) begin
            transaction(1,0,22'b1<<n,$random,n[1:0],n[0],0);
            transaction(0,0,22'b1<<n,0,0,~n[0],0);
        end
        transaction(0,0,22'h3fffff,0,0,1,1);
        transaction(0,0,22'h3fffff,0,0,1,0);
        while(!ready) @(negedge clk);
        valid=1; write=1; id=1;
        @(negedge clk); check(done && error && cs_n,"ID write rejected");
        id=0;
        @(negedge clk); valid=0;
        repeat(2) @(negedge clk);
        up=0;
        @(negedge clk); check(done && error && cs_n && !drive && !m_drive,"abort");
        @(negedge clk); check(!done && !ready,"offline");
        up=1;
        transaction(0,1,0,0,0,0,0);
        $display("PASS HyperRAM FIXED=%d %d transfers, ID, mask, 22 address bits, timeout, abort",FIXED,ops);
        $finish;
    end
endmodule

module tb_variable;
    tb_hyperram #(.FIXED(0)) variable_latency();
endmodule
