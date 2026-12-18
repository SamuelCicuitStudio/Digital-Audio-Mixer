// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
module tb_input_guard;
    reg clk=0,rst=1,tick=0,started=1,fault=0,write=0;
    reg [11:0] inputs=12'hfff,changed=0;
    reg [3:0] index=0;
    reg [31:0] command=0;
    wire [11:0] held;
    wire [31:0] status;
    integer i,j;
    input_guard #(48,24) dut(clk,rst,tick,started,inputs,changed,fault,write,index,command,held,status);
    always #4 clk=~clk;
    task cycle;
        begin @(negedge clk); end
    endtask
    task send;
        input [7:0] op;
        input [15:0] token;
        input [7:0] flags;
        begin
            command={op,token,flags}; write=1; cycle;
            write=0; cycle;
        end
    endtask
    task frame;
        begin tick=1; cycle; tick=0; cycle; end
    endtask
    task check;
        input ok;
        begin
            if(ok!==1) begin
                $display("FAIL socket=%d command=%h status=%h held=%h time=%t",index,command,status,held,$time);
                $finish;
            end
        end
    endtask
    task init;
        begin
            rst=1; frame; rst=0; changed=0; inputs=12'hfff; fault=0; started=1;
            frame; check(!held && status[5:0]==0);
        end
    endtask
    task arm;
        begin
            send(8'h10,0,0); check(status[31:16]==1 && status[0]);
            frame; check(held==(12'b1<<index));
            send(8'h11,1,8'h1f); check(!status[3]);
            frame; check(status[2]);
            send(8'h11,0,8'h1f); check(!status[3]);
            send(8'h11,1,8'h1f); check(status[3] && !status[4]);
            send(8'h13,1,8'h3f); check(status[0]);
            send(8'h12,1,8'h3f); check(status[4]);
            send(8'h13,1,8'h3f); frame; check(!held && status[4]);
        end
    endtask
    initial begin
        for(i=0;i<12;i=i+1) begin
            index=i; init; inputs[i]=0;
            send(8'h10,0,0); frame; frame;
            send(8'h11,1,8'h1f); check(!status[3] && status[5]);
            init; arm;
            changed[i]=1; cycle; cycle; check(!status[3] && status[5]);
            changed=0; frame; frame; send(8'h11,1,8'h1f); check(!status[3] && held[i]);
            send(8'h10,0,0); send(8'h13,3,8'h14); frame; check(!held);
            init; arm; repeat(26) cycle; check(status[5] && !status[3]);
            init; arm; repeat(25) frame; check(status[5] && !status[3]);
            init; arm; send(8'h12,1,0); check(status[5] && !status[3]);
            init; arm; fault=1; frame; check(status[5] && !status[3]);
            init; arm; send(8'h10,1,0); frame; frame;
            send(8'h12,1,8'h3f); check(!status[3] && held[i]);
            for(j=0;j<256;j=j+1) begin
                init; send(8'h10,0,0); frame; frame;
                send(8'h11,1,j); check(status[3]==(j==31));
            end
        end
        index=12; init; send(8'h10,0,0); frame; check(!held && status==0);
        $display("PASS input_guard channels=12 eligibility=3072 stopped_tick=1 timeout=1");
        $finish;
    end
endmodule
