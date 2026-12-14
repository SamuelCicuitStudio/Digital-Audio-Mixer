// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_link;
    reg clk=0,rst=1,start=0,valid=0,first=0,last=0;
    reg [7:0] bytes[0:3574];
    reg [7:0] data;
    reg [71:0] mask;
    reg [1727:0] values;
    wire v,f,l,over,ok,bad;
    wire [7:0] dout;
    wire [71:0] active;
    wire [1727:0] rx;
    integer i,j,n;
    localparam [63:0] SAMPLE=64'h0123456789abcdef;
    always #4 clk=~clk;
    link_tx tx(clk,rst,start,32'hdeadbeef,SAMPLE,16'h5a23,mask,values,v,f,l,dout,over);
    link_rx decoder(clk,rst,start,32'hdeadbeef,SAMPLE,16'h5a23,valid,first,last,data,ok,bad,active,rx);
    task fail;
        begin
            $display("FAIL link case=%0d i=%0d ok=%b bad=%b got=%h want=%h",j,i,ok,bad,dout,bytes[i]);
            $finish;
        end
    endtask
    initial begin
        $readmemh("link.hex",bytes);
        for(i=0;i<72;i=i+1) begin
            mask[i]=i%5!=0;
            n=i*531+1;
            values[24*i+:24]=!mask[i] ? 0 : (i%2 ? -n : n);
        end
        values[47:24]=24'h800000; values[71:48]=24'h7fffff;
        @(negedge clk); rst=0;
        for(j=0;j<11;j=j+1) begin
            start=1; @(negedge clk); start=0;
            for(i=0;i<325;i=i+1) begin
                if(v!==1 || f!==(i==0) || l!==(i==324) || dout!==bytes[i] || over || ok || bad) fail;
                valid=1; first=i==0; last=i==324; data=bytes[325*j+i];
                @(negedge clk);
            end
            valid=0; first=0; last=0;
            @(negedge clk);
            if(ok!==(j==0 || j==10) || bad===ok || v!==0) fail;
            if(ok && (active!==mask || rx!==values)) fail;
        end
        valid=1; first=1;
        @(negedge clk);
        if(!bad || ok) fail;
        valid=0;
        $display("PASS link bytes=325 slots=72 golden=11 corrupt_or_stale=9 duplicate=1");
        $finish;
    end
endmodule
