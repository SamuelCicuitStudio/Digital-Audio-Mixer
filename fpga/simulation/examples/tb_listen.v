// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Offline rendering. Compress idle clocks only. Every sample goes through
// the scheduled MAC and the same shadow banks as the main design.
module tb_listen;
    reg clk=0,rst=1,open=0,wr=0,commit=0,we=0,start=0;
    reg [31:0] data,sample=0,value;
    reg [7:0] generation=1,src;
    wire configured,pending,fault,busy,done,valid,partial,clip;
    wire [7:0] applied;
    wire [5:0] dest;
    wire signed [31:0] result;
    reg [31:0] stimulus[0:307199],jobs[0:13],left;
    integer f,i,j,cursor,count,cycles,n;
    always #4 clk=~clk;
    betty_fabric dut(clk,rst,open,wr,commit,data,sample,generation,
        we,src,value,start,sample,configured,pending,fault,applied,
        busy,done,valid,dest,result,partial,clip,1'b0);
    task fail;
        begin $display("FAIL listen sample=%0d",sample); $finish; end
    endtask
    always @(negedge clk) if(fault===1) fail;
    initial begin
        $readmemh("input.hex",stimulus);
        $readmemh("jobs.hex",jobs);
        f=$fopen("main.hex","w");
        cursor=0;
        repeat(2) @(negedge clk); rst=0;
        for(i=0;i<153600;i=i+1) begin
            sample=i;
            if(i%38400==0) begin
                generation=i/38400+1;
                n=generation==4 ? 4 : 2;
                open=1; @(negedge clk); open=0;
                for(j=0;j<n;j=j+1) begin
                    data=jobs[cursor]; cursor=cursor+1; wr=1; @(negedge clk);
                end
                wr=0; data=jobs[cursor]; cursor=cursor+1;
                commit=1; @(negedge clk); commit=0;
            end
            we=1; src=0; value=stimulus[2*i]; @(negedge clk);
            src=1; value=stimulus[2*i+1]; @(negedge clk); we=0;
            start=1; @(negedge clk); start=0;
            count=0;
            cycles=0;
            while(busy && cycles<64) begin
                @(negedge clk); cycles=cycles+1;
                if(valid) begin
                    if(partial!==0 || clip!==0 || dest!==count[5:0]) fail;
                    if(count==0) left=result;
                    else $fdisplay(f,"%08h %08h",left,result);
                    count=count+1;
                end
            end
            if(count!=2 || done!==1 || applied!==generation) fail;
        end
        $fclose(f);
        $display("PASS listen stereo=153600 scenes=4");
        $finish;
    end
endmodule
