// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_flex;
    reg clk=0,rst=1,tick=0,wr=0,ack=0;
    reg [31:0] data=0;
    wire [11:0] inputs,changed;
    wire [1:0] rate;
    wire linked,started;
    wire [5:0] level;
    wire [31:0] command,status;
    integer i,j,steps;
    reg [11:0] before_mask,next_mask,up,down;
    reg [23:0] token;
    always #4 clk=~clk;
    flex_guard dut(clk,rst,tick,wr,ack,data,inputs,rate,linked,started,changed,
        level,command,status);
    task fail;
        begin
            $display("FAIL flex i=%0d j=%0d state=%h status=%h",i,j,command,status);
            $finish;
        end
    endtask
    task send;
        input reply;
        input [31:0] value;
        begin
            wr=!reply; ack=reply; data=value;
            @(negedge clk); wr=0; ack=0;
        end
    endtask
    task advance;
        begin tick=1; @(negedge clk); tick=0; @(negedge clk); end
    endtask
    initial begin
        repeat(3) @(negedge clk); rst=0;
        up=0; down=0; steps=0;
        send(0,32'hc0000);
        if(rate!==1 || status[31:24]!==1) fail;
        advance;
        send(0,0); send(0,32'h140000);
        if(linked!==0 || rate!==1 || inputs!==63 || status[31:24]!==3) fail;
        for(i=0;i<26;i=i+1) begin
            before_mask=inputs;
            if(i==0) next_mask=12'h13f;
            else if(i==1) next_mask=12'h13d;
            else if(i<14) next_mask=inputs^(1<<(i-2));
            else next_mask=inputs^(1<<(25-i));
            send(0,32'h40000|next_mask);
            token=command[23:0];
            if(changed!==(before_mask^next_mask) || token[11:0]!==next_mask) fail;
            send(1,{8'h51,token});
            for(j=31;j>=0;j=j-1) begin
                advance;
                if(level!==j || inputs!==before_mask) fail;
                steps=steps+1;
            end
            advance;
            if(command[26:24]!==3) fail;
            send(0,32'h40000); send(1,{8'ha2,token}); send(1,{8'h51,token^24'h001000});
            repeat(7) advance;
            if(inputs!==before_mask || command[26:24]!==3 || level!==0) fail;
            send(1,{8'h51,token});
            send(1,{8'ha2,token^24'h000001});
            repeat(7) advance;
            if(inputs!==before_mask || command[26:24]!==4 || level!==0) fail;
            send(1,{8'ha2,token});
            repeat(19) @(negedge clk);
            if(inputs!==before_mask || command[26:24]!==5) fail;
            advance;
            if(inputs!==next_mask || level!==0) fail;
            up=up|(inputs & ~before_mask); down=down|(~inputs & before_mask);
            for(j=1;j<=32;j=j+1) begin
                advance;
                if(inputs!==next_mask || level!==j) fail;
                steps=steps+1;
            end
            if(command[26:24]!==0 || changed!==0) fail;
        end
        if(inputs!==12'h13d || up!==4095 || down!==4095 || steps!=1664 ||
            status[31:24]!==133) fail;
        $display("PASS flex changes=26 steps=1664 rejects=133 stopped_tick=1 held=1");
        $finish;
    end
endmodule
