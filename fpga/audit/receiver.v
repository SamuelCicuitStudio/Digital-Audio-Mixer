// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_receiver;
    reg clk=0,rst=1,start=0,consume=0;
    reg [7:0] data;
    wire queued,last,audio,malformed,refused;
    wire [7:0] head;
    wire [63:0] tag;
    wire [1727:0] pcm;
    integer fd,code,length,idx,ok,good=0,bad=0,drop=0,frames=0;
    reg [3:0] events;
    always #4 clk=~clk;
    mac_rx #(72) dut(clk,rst,start,data,48'h020000000001,48'h020000000002,
        32'hc0000201,32'hc0000202,32'd7,8'd1,consume,queued,last,head,
        audio,malformed,refused,tag,pcm,1'b1);
    task fail;
        begin
            $display("FAIL receiver frame=%0d index=%0d expected=%0d event=%0d",frames,idx,code,events);
            $finish;
        end
    endtask
    initial begin
        fd=$fopen("cases.hex","r");
        if(fd==0)fail;
        repeat(4)@(negedge clk);
        rst=0;
        while($fscanf(fd,"%h %h",code,length)==2)begin
            start=1;events=0;
            for(idx=0;idx<length;idx=idx+1)begin
                ok=$fscanf(fd,"%h",data);
                if(ok!=1)fail;
                @(negedge clk);
                if({audio,malformed,refused}!==0)fail;
            end
            start=0;
            repeat(12)begin
                @(negedge clk);
                if({audio,malformed,refused}!==0)begin
                    if(events!=0)fail;
                    case({audio,malformed,refused})
                    3'b100:begin events=1;good=good+1;if(tag!==3)fail;end
                    3'b010:begin events=2;bad=bad+1;end
                    3'b001:begin events=3;drop=drop+1;end
                    default:fail;
                    endcase
                end
            end
            if(events!==code || queued!==(frames>=20))fail;
            frames=frames+1;
        end
        $fclose(fd);
        if(good!=129 || bad!=18 || drop!=129 || frames!=277)fail;
        consume=1;
        for(idx=0;idx<60;idx=idx+1)begin
            if(!queued || last!==(idx==59) || (idx<6 && head!==8'hff))fail;
            @(negedge clk);
        end
        if(queued)fail;
        $display("PASS receiver frames=277 accepted=129 malformed=18 refused=129 management=1");
        $finish;
    end
endmodule
