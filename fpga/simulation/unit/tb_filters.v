// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_filters;
    `include "phase1.vh"
    reg clk=0, rst=1, valid=0, bypass;
    reg signed [31:0] x, fir_y, iir_y;
    reg [95:0] k;
    reg [159:0] b;
    reg fc, bc;
    wire fr, br, fv, bv, fir_clip, iir_clip;
    wire signed [31:0] f, y;
    integer i, j, fd, fields;
    stream_fir #(3) fir(clk,rst,valid,bypass,fr,x,k,fv,f,fir_clip);
    stream_biquad iir(clk,rst,valid,bypass,br,x,b,bv,y,iir_clip);
    always #4 clk=~clk;
    initial begin
        fd=$fopen("filters.hex","r");
        @(negedge clk);
        rst=0;
        for(i=1;i<=FILTERS_ROWS;i=i+1) begin
            fields=$fscanf(fd,"%h %h %h %h %h %h %h %h",x,k,b,bypass,fir_y,fc,iir_y,bc);
            valid=1;
            #1;
            if (fields!=8 || {fr,br}!==2'b11) begin
                $display("FAIL filters handshake row %0d",i);
                $finish;
            end
            for(j=0;j<=9;j=j+1) begin
                @(posedge clk); #1;
                if (fv !== (j==7) || bv !== (j==9) ||
                    (j==7 && {f,fir_clip} !== {fir_y,fc}) ||
                    (j==9 && {y,iir_clip} !== {iir_y,bc})) begin
                    $display("FAIL filters row %0d cycle %0d fir %h/%b vs %h/%b iir %h/%b vs %h/%b",
                              i,j,f,fir_clip,fir_y,fc,y,iir_clip,iir_y,bc);
                    $finish;
                end
                @(negedge clk);
                // Poison the buses after acceptance. Busy engines cannot reload.
                valid=(j<5);
                x=~x; b=~b; k=~k; bypass=!bypass;
            end
        end
        $fclose(fd);
        $display("PASS filters rows=%0d", FILTERS_ROWS);
        $finish;
    end
endmodule
