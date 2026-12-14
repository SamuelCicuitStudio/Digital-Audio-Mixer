// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Read decimal samples and independent bit-model predictions without
// allocating a multi-million word HDL memory. Save actual HDL output.
module tb_numeric;
    reg clk=0,rst=1,send=0,wr=0,apply=0;
    reg signed [23:0] x;
    reg [9:0] address;
    reg [31:0] data;
    wire valid,ready,error,clipped;
    wire [16:0] gain;
    wire signed [23:0] y;
    wire signed [31:0] tap;
    wire [18:0] monitor;
    integer inp,out,group,groups,sample,frames,n,code,reference,control,clip,post,rc,t,total;
    always #4 clk=~clk;
    reg wr_q=0,apply_q=0;
    reg [9:0] address_q;
    reg [31:0] data_q;
    always @(posedge clk) begin
        wr_q<=!rst && wr;
        apply_q<=!rst && apply;
        address_q<=address;
        data_q<=data;
    end
    betty_strip #(1) dut(clk,rst,send,1'b0,x,24'd0,24'd0,wr_q,apply_q,address_q,data_q,
        ready,,,error,,valid,clipped,y,,gain,tap,monitor);
    task fail;
        begin
            $display("FAIL numeric case=%0d sample=%0d cycles=%0d x=%0d y=%0d ref=%0d gain=%0d want=%0d clip=%0d expected=%0d eq=%0d post=%0d",group,sample,t,x,y,reference,gain,control,clipped,clip,tap,post);
            $display("address=%d data=%h rc=%d err=%b ready=%b",address_q,data_q,rc,error,ready);
            $finish;
        end
    endtask
    initial begin
        inp=$fopen("stimulus.txt","r"); out=$fopen("measured.txt","w");
        if(inp==0 || out==0) fail;
        rc=$fscanf(inp,"%d",groups);
        if(rc!=1 || groups<1) fail;
        total=0;
        for(group=0;group<groups;group=group+1) begin
            rst=1;repeat(3) @(negedge clk);rst=0;
            rc=$fscanf(inp,"%d",frames);
            if(rc!=1 || frames<=0) fail;
            for(n=0;n<585;n=n+1) begin
                rc=$fscanf(inp,"%h",data);
                if(rc!=1) fail;
                address=n; wr=1; @(negedge clk); if(error) fail;
            end
            wr=0; apply=1; address=0; @(negedge clk); apply=0; repeat(2) @(negedge clk);
            for(sample=0;sample<frames;sample=sample+1) begin
                rc=$fscanf(inp,"%d%d%d%d%d",code,reference,control,clip,post);
                if(rc!=5 || ready!==1 || error) fail;
                x=code[23:0];send=1;@(negedge clk);send=0;t=0;
                while(!valid && t<204) begin @(negedge clk); t=t+1; end
                if(t!=199 || valid!==1 || y!==reference[23:0] || gain!==control[16:0] ||
                    clipped!==clip[0] || tap!==post) fail;
                $fdisplay(out,"%0d %0d %0d %0d %0d",y,gain,clipped,tap,monitor);
                total=total+1;
            end
        end
        $fclose(inp); $fclose(out);
        $display("PASS numeric profiles=%0d samples=%0d clocks=199",groups,total);
        $finish;
    end
endmodule
