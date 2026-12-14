// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_shared_dot;
    reg clk=0,rst=1,valid,first,last;
    reg signed [31:0] x,coefficient,expected;
    reg clip;
    wire out_valid,clipped;
    wire signed [31:0] result;
    reg [2:0] queue,clips;
    reg [95:0] values;
    integer source,n,i,rows,completed,aborts;
    always #4 clk=~clk;
    shared_dot dut(clk,rst,valid,first,last,x,coefficient,out_valid,clipped,result);
    initial begin
        source=$fopen("dot.hex","r");
        completed=0; aborts=0;
        n=$fscanf(source,"%d",rows);
        if(n!=1 || rows<10000) begin $display("FAIL shared_dot length"); $finish; end
        for(i=0;i<rows;i=i+1) begin
            n=$fscanf(source,"%h %h %h %h %h %h %h %h",rst,valid,first,last,x,coefficient,expected,clip);
            if(n!=8) begin $display("FAIL shared_dot input"); $finish; end
            @(negedge clk);
            if(rst) begin
                if(queue!=0) aborts=aborts+1;
                queue=0;
            end
            if(out_valid!==queue[2] || (out_valid && {result,clipped}!=={values[95:64],clips[2]})) begin
                $display("FAIL shared_dot row=%0d actual=%h expected=%h",i,result,values[95:64]);
                $finish;
            end
            if(out_valid) completed=completed+1;
            queue={queue[1:0],!rst && valid && last};
            values={values[63:0],expected};
            clips={clips[1:0],clip};
        end
        if(queue!=0 || completed!=264 || aborts!=1) begin
            $display("FAIL shared_dot counts completed=%0d aborts=%0d",completed,aborts);
            $finish;
        end
        $display("PASS shared_dot jobs=%0d clocks=%0d tail=3 reset_abort=%0d",completed,rows,aborts);
        $finish;
    end
endmodule
