// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_edits;
    reg clk=0,rst=1,send=0,wr=0,apply=0;
    reg signed [23:0] x;
    reg [9:0] address;
    reg [31:0] data;
    reg [31:0] memory[0:135134];
    wire valid,ready,error,pending;
    wire [18:0] monitor;
    integer limited,pcm_peak;
    wire signed [23:0] y;
    wire signed [31:0] tap;
    integer inp,scenario,mode,fs,pre,frames,steps,rc,i,t,code,peak,rail;
    always #4 clk=~clk;
    reg wr_q=0,apply_q=0;
    reg [9:0] address_q;
    reg [31:0] data_q;
    always @(posedge clk) begin
        wr_q<=!rst && wr;
        apply_q<=!rst && apply;
        address_q<=address;
        data_q<=data;
    end
    betty_strip #(1) dut(clk,rst,send,1'b0,x,24'd0,24'd0,wr_q,apply_q,address_q,data_q,
        ready,,pending,error,,valid,,y,,,tap,monitor);
    task fail;
        begin
            $display("FAIL edits rate=%0d mode=%d i=%0d cycles=%0d error=%b pending=%b",fs,mode,i,t,error,pending);
            $finish;
        end
    endtask
    task configure;
        input integer index;
        integer j;
        begin
            if(pending) fail;
            for(j=0;j<585;j=j+1) begin
                data=memory[index*585+j]; address=j; wr=1;
                @(negedge clk); if(error) fail;
            end
            wr=0; apply=1; address=index!=0 && mode!=1;
            @(negedge clk); apply=0; repeat(2) @(negedge clk);
            if(error) fail;
        end
    endtask
    initial begin
        inp=$fopen("edits.txt","r");
        if(inp==0)fail;
        for(scenario=0;scenario<9;scenario=scenario+1) begin
            mode=scenario%3;
            rst=1; repeat(3) @(negedge clk); rst=0;
            rc=$fscanf(inp,"%d%d%d%d",fs,pre,frames,steps);
            if(rc!=4 || steps<1 || steps>230)fail;
            for(i=0;i<(steps+1)*585;i=i+1) begin
                rc=$fscanf(inp,"%h",data); if(rc!=1)fail;
                memory[i]=data;
            end
            configure(0); peak=0; rail=0; limited=0; pcm_peak=0;
            for(i=0;i<frames;i=i+1) begin
                // Live commits switch after finish. Large preset changes
                // use the ordinary 32-down, clear and 32-up path.
                if(i>=pre-1 && (i-pre+1)%4==0 && (i-pre+1)/4<steps)
                    configure(1+(i-pre+1)/4);
                // Include the clear-state clock after a zero-level sample.
                repeat(2) @(negedge clk);
                rc=$fscanf(inp,"%d",code);
                if(rc!=1 || ready!==1 || error)fail;
                x=code[23:0]; send=1; @(negedge clk); send=0; t=0;
                while(!valid && t<204)begin @(negedge clk); t=t+1; end
                if(t!=199 || valid!==1 || ^tap===1'bx || ^y===1'bx)fail;
                if(i>=pre) begin
                    if(y==24'h7fffff || y==24'h800000)rail=rail+1;
                    if(monitor[18])limited=limited+1;
                    if(y>pcm_peak)pcm_peak=y;
                    if(-y>pcm_peak)pcm_peak=-y;
                    if(tap>peak)peak=tap;
                    if(-tap>peak)peak=-tap;
                end
            end
            if(pending || (mode==0 && (limited==0 || peak<=134217728)) || (mode!=0 && (rail!=0 || limited!=0 || peak>=134217728)))fail;
            $display("EDIT %0d %0d %0d %0d %0d %0d %0d %0d",fs,mode,steps,peak,rail,limited,pcm_peak,frames);
        end
        $display("PASS edits cases=9"); $finish;
    end
endmodule
