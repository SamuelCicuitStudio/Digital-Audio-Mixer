// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module gateway_trial #(parameter U=6,LEADER=2)(output reg finished);
    reg clk=0,rst=1,tick=0,break_path=0,corrupt=0;
    reg [U-1:0] carrier=0,session=0;
    reg [31:0] number=32'hfffffffe;
    wire [21:0] tx[0:U-1];
    wire [U-1:0] owner,window;
    wire [U-1:0] serving=owner & carrier & session;
    wire [31:0] errors[0:U-1];
    wire [5:0] selected[0:U-1];
    integer i,j,delay,longest,changes;
    genvar g;
    always #4 clk=~clk;
    generate
        for(g=0;g<U;g=g+1) begin: node
            localparam PREV=g==0 ? 0 : g-1;
            localparam NEXT=g==U-1 ? g : g+1;
            localparam [2:0] SLOT=g;
            wire [10:0] a=g==0 || (break_path && g==U-1) ? 0 : tx[PREV][21:11];
            wire [10:0] b=g==U-1 || (break_path && g==U-2) ? 0 : tx[NEXT][10:0];
            wire [10:0] rx_a=a ^ ((corrupt && g==U-1 && a[9]) ? 11'd1 : 11'd0);
            gateway dut(clk,rst,tick,g==LEADER,carrier[g],session[g],g!=0,g!=U-1,SLOT,
                32'd9,number,16'd1,{b,rx_a},tx[g],window[g],owner[g],selected[g],errors[g]);
        end
    endgenerate
    task fail;
        begin
            $display("FAIL gateway U=%0d round=%0d owner=%b serving=%b session=%b selected=%b errors=%0d",
                U,number,owner,serving,session,selected[LEADER],errors[U-1]);
            $finish;
        end
    endtask
    always @(negedge clk) begin
        if(!rst && ((owner & (owner-1'b1))!=0 || (^owner===1'bx))) fail;
    end
    task poll;
        begin
            tick=1; @(negedge clk); tick=0;
            number=number+1;
            repeat(650) @(negedge clk);
        end
    endtask
    task expect_port;
        input integer which;
        begin
            delay=0;
            while(serving!==(1<<which) && delay<24) begin
                poll;
                delay=delay+1;
            end
            if(serving!==(1<<which)) fail;
            if(delay>longest) longest=delay;
            changes=changes+1;
            repeat(7) begin poll; if(serving!==(1<<which)) fail; end
        end
    endtask
    initial begin
        finished=0; longest=0; changes=0;
        repeat(4) @(negedge clk); rst=0;
        // A switch may assert carrier at every box. No session means no audio.
        carrier={U{1'b1}};
        repeat(6) poll;
        if(serving!==0 || owner!==(1<<LEADER)) fail;
        for(i=0;i<U;i=i+1) begin
            session=1<<i;
            expect_port(i);
            // A second connection must not take an active owner's place.
            j=(i+1)%U;
            session[j]=1;
            repeat(8) begin poll; if(serving!==(1<<i)) fail; end
            session[j]=0;
            repeat(7) poll;
        end
        // Bad grants and an isolated last unit stop service. Reconnect.
        corrupt=1; repeat(3) poll;
        if(serving!==0 || errors[U-1]==0) fail;
        corrupt=0; expect_port(U-1);
        break_path=1; repeat(9) poll;
        if(serving!==0) fail;
        break_path=0; expect_port(U-1);
        carrier[U-1]=0;
        repeat(16) poll;
        if(serving!==0 || owner!==(1<<LEADER)) fail;
        carrier[U-1]=1;
        expect_port(U-1);
        $display("GATEWAY units=%0d timing_leader=%0d changes=%0d longest=%0d",U,LEADER,changes,longest);
        finished=1;
    end
endmodule

module tb_gateway;
    wire a,b,c;
    gateway_trial #(2,0) two(a);
    gateway_trial #(3,1) three(b);
    gateway_trial #(6,2) six(c);
    initial begin
        wait(a && b && c);
        $display("PASS gateway positions=11 overlap=0 dual_pc=1 corrupt=1 reconnect=1");
        $finish;
    end
    initial begin #1500000; $display("FAIL gateway timeout"); $finish; end
endmodule
