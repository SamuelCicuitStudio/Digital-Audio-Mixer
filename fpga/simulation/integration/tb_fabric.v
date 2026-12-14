// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_fabric;
    reg clk=0,rst=1,open=0,wr=0,commit=0,we=0,start=0;
    reg [31:0] data,apply_at,frame,source_value,expected;
    reg [7:0] generation,source_id;
    wire configured,pending,fault,busy,done,out_valid,partial,clip;
    wire [7:0] applied;
    wire [5:0] dest;
    wire signed [31:0] result;
    reg loss,over;
    integer f,n,op,a,b,count,frames,rows,cycles,total,gen,limit,rejects;
    always #4 clk=~clk;
    betty_fabric dut(clk,rst,open,wr,commit,data,apply_at,generation,
        we,source_id,source_value,start,frame,configured,pending,fault,applied,
        busy,done,out_valid,dest,result,partial,clip,1'b0);

    task fail;
        begin
            $display("FAIL fabric frame=%d op=%d a=%h b=%h clk=%d bus=%d/%d actual=%h/%b/%b expected=%h/%b/%b fault=%b gen=%d",
                frames,op,a,b,cycles,dest,count,result,partial,clip,expected,loss,over,fault,applied);
            $finish;
        end
    endtask
    initial begin
        @(negedge clk); rst=0;
        f=$fopen("fabric.hex","r");
        frames=0; op=0; total=0; rejects=0;
        while(op!=6) begin
            n=$fscanf(f,"%h %h %h",op,a,b);
            if(n!=3) fail;
            data=a;
            case(op)
                0: rst=1;
                1: open=1;
                2: wr=1;
                3: begin
                    commit=1;
                    n=$fscanf(f,"%h %h",generation,apply_at);
                    if(n!=2) fail;
                end
                4: begin we=1; source_id=a; source_value=b; b=0; end
                5: begin
                    start=1; frame=a;
                    n=$fscanf(f,"%h %h %h",gen,rows,limit);
                    if(n!=3) fail;
                end
                6: begin end
                default: fail;
            endcase
            @(negedge clk);
            rst=0; open=0; wr=0; commit=0; we=0; start=0;
            if (fault!==b[0] || out_valid!==0 || done!==0) fail;
            if (fault) rejects=rejects+1;
            if(op==5) begin
                if(busy!==1 || configured!==1 || gen!=={24'b0,applied}) fail;
                count=0;
                for(cycles=1;cycles<=limit;cycles=cycles+1) begin
                    @(negedge clk);
                    if(cycles==3 && frames==0) start=1;
                    if(cycles==4 && frames==0) start=0;
                    if(fault!==(cycles==4 && frames==0)) fail;
                    if(out_valid===1) begin
                        n=$fscanf(f,"%h %h %h",expected,loss,over);
                        if(n!=3 || dest!==count[5:0] || partial!==loss || clip!==over || result!==expected) fail;
                        count=count+1;
                    end else if(out_valid!==0) fail;
                    if(done!==(cycles==limit) || busy!==(cycles!=limit)) fail;
                end
                if(count!=rows) fail;
                frames=frames+1; total=total+count;
            end
        end
        if(frames<4096 || rejects!=6) fail;
        $display("PASS fabric frames=%0d buses=%0d rejections=%0d",frames,total,rejects);
        $finish;
    end
endmodule
