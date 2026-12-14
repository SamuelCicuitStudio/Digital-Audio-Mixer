// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_main_pair;
    reg clk=0,rst=1,valid=0,bypass=0,write=0,commit=0;
    reg [31:0] configs[0:1754];
    reg [48:0] samples[0:767];
    reg [65:0] expected[0:767];
    reg [9:0] addr=0;
    reg [31:0] data=0;
    reg signed [23:0] left=0,right=0;
    wire ready,configured,pending,fault,out_valid,overload;
    wire signed [23:0] l,r;
    wire [16:0] gain;
    integer rate,n,t,k,i,count,latency,errors,fd;
    main_pair dut(clk,rst,valid,bypass,left,right,write,commit,addr,data,
        ready,configured,pending,fault,out_valid,overload,l,r,gain);
    always #4 clk=~clk;
    task fail;
        begin
            errors=errors+1;
            if (errors<4) $display("ERROR rate=%d n=%d t=%d actual=%h expected=%h",
                rate,n,t,{overload,gain,l,r},expected[k]);
        end
    endtask
    initial begin
        $readmemh("bank.hex",configs);
        $readmemh("input.hex",samples);
        $readmemh("expected.hex",expected);
        fd=$fopen("pair.txt","w");
        errors=0; latency=-1;
        for (rate=0;rate<3;rate=rate+1) begin
            rst=1; repeat(3) @(negedge clk); rst=0;
            for (i=0;i<585;i=i+1) begin
                write=1; addr=i[9:0]; data=configs[rate*585+i];
                @(negedge clk);
            end
            write=0; commit=1; @(negedge clk); commit=0;
            repeat(3) @(negedge clk);
            for (n=0;n<256;n=n+1) begin
                k=rate*256+n;
                {bypass,left,right}=samples[k];
                if (!ready || !configured || pending || fault) fail;
                count=0;
                for(t=0;t<(2604>>rate);t=t+1) begin
                    valid=t==0;
                    @(negedge clk);
                    if (dut.done_l!==dut.done_r || fault) fail;
                    if (out_valid) begin
                        if (latency<0) latency=t;
                        if (latency!=t || {overload,gain,l,r}!==expected[k]) fail;
                        $fdisplay(fd,"%d %d %d %h",rate,n,t,{overload,gain,l,r});
                        count=count+1;
                    end
                end
                if (count!=1) fail;
            end
        end
        $fclose(fd);
        if (errors==0) $display("PASS 768 stereo frames latency=%0d",latency);
        else $display("FAILED %0d",errors);
        $finish;
    end
endmodule
