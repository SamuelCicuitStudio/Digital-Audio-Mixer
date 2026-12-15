// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise the loader against the real mono coefficient validator.
// Do not bypass the validator for checksum-correct, illegal parameters.
module tb_pa_profile;
    reg clk=0,rst,locked,wr,sticky;
    reg [15:0] addr;
    reg [31:0] data;
    reg [2:0] units,position;
    wire fault,configured,write_cfg,commit,permit;
    wire [215:0] pan_l,pan_r;
    wire [2:0] owner;
    wire [15:0] scene;
    wire [31:0] status;
    reg [31:0] cfg[0:21059];
    reg [31:0] digest,header;
    integer n,p,o,j,bad,good,negative;
    always #4 clk=~clk;
    always @(posedge clk) begin
        if(rst) sticky<=0;
        else if(fault) sticky<=1;
    end
    pa_profile profile(clk,rst,locked,wr,addr,data,units,position,sticky,
        configured,write_cfg,commit,permit,pan_l,pan_r,owner,scene,status);
    strip_bank #(1) bank(.clk(clk),.rst(rst),.wr(write_cfg),.commit(commit),
        .addr(addr[9:0]),.data(data),.accept(1'b0),.finish(1'b0),
        .fault(fault),.configured(configured));

    task fail;
        begin
            $display("FAIL pa_profile fault=%0d n=%0d p=%0d owner=%0d status=%h addr=%h",
                     bad,n,p,o,status,addr);
            $finish;
        end
    endtask
    task send;
        input [15:0] a;
        input [31:0] value;
        begin
            addr=a; data=value; wr=1; @(negedge clk); wr=0;
            if(a!=16'h0a19 && permit!==0) fail;
        end
    endtask
    task push;
        input [15:0] a;
        input [31:0] value;
        begin
            send(a,value);
            digest={digest[26:0],digest[31:27]}^value;
        end
    endtask
    function [31:0] gain;
        input integer k;
        begin
            case(k)
                0: gain=131072;
                1: gain=131071;
                2: gain=0;
                23: gain=262143;
                default: gain=k*919;
            endcase
        end
    endfunction
    task check_one;
        begin
            units=n; position=p; locked=0; wr=0; rst=1;
            repeat(3) @(negedge clk); rst=0;
            if(permit!==0 || status[3:0]!==0) fail;
            digest=32'h42545901;
            header=(32'h85ef<<16)+(p<<6)+(n<<3)+o;
            case(bad)
                1: header=header & 65535;
                2: header=header | 512;
                3: header=(header & ~7) | n;
                4: header=(header & ~(7<<6)) | (n<<6);
                5: header=(header & 32'hffff0000) | 8;
                6: header=(header & 32'hffff0000) | 56;
                7: locked=1;
                8: send(16'h0a01,1);
                9: send(16'h0a00,header);
                10: send(16'h0a19,digest);
                11: send(16'h0c00,0);
                12: send(16'h0a1a,0);
            endcase
            push(16'h0a00,header);
            // An unrelated register must leave the transfer alone.
            send(16'h0900,0);
            for(j=0;j<24;j=j+1) begin
                if(bad==13 && j==12) push(16'h0a0d,gain(j));
                if(bad!=14 || j!=23)
                    push(16'h0a01+j,gain(j) | ((bad==15 && j==7) ? 262144 : 0));
            end
            for(j=0;j<585;j=j+1) begin
                if(bad==16 && j==204) push(16'h0c00+j,cfg[j]);
                if(bad==17 && j==241) locked=1;
                if(bad!=18 || j!=584)
                    push(16'h0c00+j,(bad==19 && j==72) ? 1 :
                                     (bad==20 && j==584) ? 32769 : cfg[j]);
            end
            if(bad==21) push(16'h0e49,0);
            if(bad==22) locked=1;
            if(bad==23) units=5;
            if(bad==24) position=0;
            if(bad!=25) send(16'h0a19,digest^(bad==26));
            repeat(3) @(negedge clk);
            if(bad==27 || bad==28) begin
                if(permit!==1) fail;
                if(bad==28) locked=1;
                send(bad==27 ? 16'h0a19 : 16'h0a00,digest);
            end
            locked=1;
            repeat(2) @(negedge clk);
            if(bad==0) begin
                if(permit!==1 || owner!==o[2:0] || scene!==16'h85ef ||
                   status!=={header[31:16],header[8:0],7'h73}) fail;
                for(j=0;j<12;j=j+1)
                    if(pan_l[j*18+:18]!==gain(j) || pan_r[j*18+:18]!==gain(j+12)) fail;
                good=good+1;
            end else begin
                if(permit!==0) fail;
                if((bad==19 || bad==20) && sticky!==1) fail;
                if((bad==23 || bad==24) && status[5]!==0) fail;
                if((bad<23 || bad>25) && (status[3] | status[2])!==1) fail;
                negative=negative+1;
            end
        end
    endtask
    initial begin
        $readmemh("profiles.hex",cfg);
        good=0; negative=0; bad=0;
        for(n=2;n<=6;n=n+1)
            for(p=0;p<n;p=p+1)
                for(o=0;o<n;o=o+1) check_one;
        n=6; p=2; o=4;
        for(bad=1;bad<=28;bad=bad+1) check_one;
        $display("PASS pa_profile legal=%0d denied=%0d",good,negative);
        $finish;
    end
endmodule
