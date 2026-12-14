// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Load and publish a polarity change while samples keep arriving.
module tb_strip_live;
    reg clk=0,rst=1,wr=0,commit=0,valid=0;
    reg [9:0] addr=0;
    reg [31:0] data=0;
    wire ready,configured,pending,fault,bank,strobe,clip;
    wire signed [23:0] l,r;
    wire [16:0] gain;
    integer i,t,j,scale,observed;
    betty_strip dut(clk,rst,valid,1'b0,24'sd4194304,-24'sd2097152,24'sd0,
               wr,commit,addr,data,ready,configured,pending,fault,bank,strobe,clip,l,r,gain,,);
    always #4 clk=~clk;
    function [31:0] word;
        input integer index;
        input invert;
        begin
            if(index<35) word=(index%5==0) ? 32'h20000000 : 0;
            else if(index>=48) word=32768;
            else case(index)
                39: word=32'h01000800;
                43: word=65536;
                44: word=8388607;
                46: word=invert ? 229376 : 32768;
                default: word=0;
            endcase
        end
    endfunction

    initial begin
        @(negedge clk); rst=0;
        for(i=0;i<560;i=i+1) begin
            wr=1;addr=i;data=word(i,0);
            @(negedge clk);
        end
        wr=0; commit=1; @(negedge clk); commit=0; @(negedge clk);
        observed=0;
        for(i=0;i<70;i=i+1) begin
            if(!ready) begin $display("FAIL strip_live stalled %d",i); $finish; end
            if(i<3) scale=32;
            else if(i<67) scale=34-i;
            else scale=-32;
            for(t=0;t<240;t=t+1) begin
                j=i*240+t;
                valid=(t==0);
                wr=j<560 || j==600;
                addr=(j==600) ? 0 : j;
                data=word(j,1);
                commit=(j==560);
                @(negedge clk);
                if(strobe!==(t==223) || fault!==(j==600)) begin
                    $display("FAIL strip_live strobe/fault %d",j);
                    $finish;
                end
                if(strobe) begin
                    if(clip || l!==(scale*131072) || r!==(-scale*65536)) begin
                        $display("FAIL strip_live frame %0d gain %0d got %0d/%0d",i,scale,l,r);
                        $finish;
                    end
                    observed=observed+1;
                end
            end
        end
        valid=1; @(negedge clk); valid=0;
        repeat(89) @(negedge clk);
        rst=1; @(negedge clk); rst=0;
        repeat(240) begin
            @(negedge clk);
            if(configured || ready || strobe || pending || l!==0 || r!==0) begin
                $display("FAIL strip_live reset");
                $finish;
            end
        end
        $display("PASS strip_live frames=%0d busy_commit=1 reset=1",observed);
        $finish;
    end
endmodule
