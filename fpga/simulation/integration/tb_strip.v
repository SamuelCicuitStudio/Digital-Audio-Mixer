// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_strip;
    reg clk=0,rst=1,valid=0,bypass=0,wr=0,commit=0;
    reg [9:0] addr;
    reg [31:0] data;
    reg signed [23:0] l,r,k;
    wire ready,configured,pending,fault,bank,strobe,clip;
    wire signed [23:0] left,right;
    wire [16:0] gain;
    reg [23:0] yl,yr;
    reg [31:0] el,er;
    reg [16:0] expected;
    reg error_bit,previous;
    integer f,n,op,a,b,i,cycles,frames,swaps;
    always #4 clk=~clk;
    betty_strip dut(clk,rst,valid,bypass,l,r,k,wr,commit,addr,data,
                    ready,configured,pending,fault,bank,strobe,clip,left,right,gain,,);

    task control;
        input write,apply,fail;
        input [9:0] index;
        input [31:0] word;
        begin
            wr=write; commit=apply; addr=index; data=word;
            @(negedge clk);
            wr=0; commit=0;
            if(fault!==fail) begin
                $display("FAIL strip configuration index %d fault %b expected %b",index,fault,fail);
                $finish;
            end
        end
    endtask
    initial begin
        @(negedge clk); rst=0;
        f=$fopen("strip.hex","r");
        frames=0; swaps=0; op=0; previous=0;
        while(op!=5) begin
            n=$fscanf(f,"%h %h %h",op,a,b);
            if(n!=3) begin $display("FAIL strip stimulus"); $finish; end
            case(op)
              1: control(1,0,0,a,b);
              2: begin control(0,1,0,0,0); swaps=swaps+1; end
              3: begin
                bypass=a; l=b;
                n=$fscanf(f,"%h %h %h %h %h %h %h %h",r,k,yl,yr,expected,error_bit,el,er);
                if(!ready) @(negedge clk);
                if(n!=8 || ready!==1) begin $display("FAIL strip ready"); $finish; end
                valid=1; @(negedge clk); valid=0;
                cycles=0;
                while(strobe!==1 && cycles<256) begin
                    @(negedge clk); cycles=cycles+1;
                end
                if(cycles!=223 || {left,right,gain,clip,dut.l,dut.r}!=={yl,yr,expected,error_bit,el,er}) begin
                    $display("FAIL strip %d cycles %d got %h %h %h %b %h %h",frames,cycles,left,right,gain,clip,dut.l,dut.r);
                    $display("expected %h %h %h %b %h %h",yl,yr,expected,error_bit,el,er);
                    $finish;
                end
                frames=frames+1;
              end
              4: begin
                previous=bank;
                control(1,0,0,0,0); control(1,0,1,3,0);
                control(0,1,1,0,0);
                for(i=0;i<4;i=i+1) control(1,0,0,i,0);
                control(1,0,1,4,32'h20000000);
                control(0,1,1,0,0);
                if(bank!==previous || pending) begin $display("FAIL strip rejection"); $finish; end
              end
              5: begin
                if(swaps!=6 || frames!=4167) begin $display("FAIL strip count %0d",frames); $finish; end
                $display("PASS strip frames=%0d profiles=%0d clocks=%0d",frames,swaps,cycles);
              end
              default: begin $display("FAIL strip op"); $finish; end
            endcase
        end
        $finish;
    end
endmodule
