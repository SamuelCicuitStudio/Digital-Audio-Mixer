// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_duplex;
    reg clk=0,rst=1,tick=0,rv=0,write=0,last=0;
    reg [63:0] cursor=0;
    reg [15:0] slack=0;
    reg [1727:0] capture;
    reg [7:0] data,byte_in,rate;
    wire [7:0] out,head;
    wire available,management,mgmt_last,valid,tv;
    wire [1727:0] playback;
    wire [31:0] missing,rejected,bad,dropped,overruns,arrival;
    wire [2:0] high;
    reg [7:0] golden[0:17639];
    integer t,n,j,slot,k,base,a,b,period,offset;
    reg [23:0] expected;
    always #4 clk=~clk;
    betty_network #(72) dut(clk,rst,tick,cursor,slack,48'h020000000001,48'h020000000002,
        32'hc0000201,32'hc0000202,32'd7,rate,capture,playback,valid,rv,data,tv,out,
        write,last,byte_in,available,1'b0,management,mgmt_last,head,missing,
        rejected,high,bad,dropped,overruns,arrival,1'b1,,,);
    task fail;
        begin
            $display("FAIL duplex rate=%0d n=%d t=%d a=%d b=%d data=%h valid=%b bad=%d lost=%d refused=%d",rate,n,t,a,b,out,valid,bad,missing,rejected);
            $finish;
        end
    endtask
    initial begin
        $readmemh("duplex.hex",golden);
        offset=0;
        for(rate=0;rate<3;rate=rate+1) begin
            rst=1; cursor=0; tick=0; write=0; last=0; rv=0;
            repeat(5) @(negedge clk); rst=0;
            period=125000000/(48000<<rate);
            for(k=0;k<366;k=k+1) begin
                rv=1; data=golden[rate*5856+366+k]; @(negedge clk);
            end
            rv=0; repeat(20) @(negedge clk);
            for(n=0;n<8;n=n+1) begin
                a=0; b=0; base=rate*5856+n*732;
                for(j=0;j<72;j=j+1)
                    capture[j*24+:24]=631337+cursor*41237+j*3181-8388608;
                for(t=0;t<period;t=t+1) begin
                    tick=t==0; slack=period-t;
                    rv=t<366 && n<7;
                    if(rv) data=golden[base+1098+t];
                    write=t<60;
                    if(write) begin
                        if(!available) fail;
                        byte_in=golden[17568+8+t]; last=t==59;
                    end
                    @(negedge clk);
                    if(t==0) begin
                        if(valid!==1) fail;
                        for(slot=0;slot<72;slot=slot+1) begin
                            expected=1262674+cursor*41237+slot*3181-8388608;
                            if(playback[slot*24+:24]!==expected) fail;
                        end
                        cursor=cursor+1;
                    end
                    if(tv) begin
                        if(a<366) begin
                            if(!offset) offset=t;
                            if(t!=offset+a || out!==golden[base+a]) fail;
                            a=a+1;
                        end else begin
                            if(t<offset+378 || out!==golden[17568+b]) fail;
                            b=b+1;
                        end
                    end
                end
                if(a!=366 || b!=72 || bad || missing || dropped || rejected || overruns) fail;
            end
        end
        $display("PASS duplex rates=3 channels=72 rx=24 tx=24 management=24 launch_index=%0d",offset);
        $finish;
    end
endmodule
