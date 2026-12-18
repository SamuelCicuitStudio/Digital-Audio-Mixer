// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise the actual 72-channel receive path at the service boundary.
// Compare emitted PCM, occupancy, drop and loss counts at the public ports.
module tb_network_grant #(parameter STREAM=0);
    reg clk=0,rst=1,tick=0,serve=0,rv=0,consume=0;
    reg [63:0] cursor;
    reg [7:0] data,rate;
    wire [(STREAM ? 25 : 1728)-1:0] pcm;
    wire valid,management,last;
    wire [31:0] missing,rejected,bad,drops,arrival,late,duplicate,overruns;
    wire [8:0] high,level;
    wire [7:0] head;
    reg [7:0] packets[0:2195],arp[0:71];
    integer r,mode,cut,k,cases,i;
    reg [23:0] wanted;
    always #4 clk=~clk;
    betty_network #(72,8,STREAM) dut(clk,rst,tick,cursor,16'd650,
        48'h020000000001,48'h020000000002,32'hc0000201,32'hc0000202,32'd7,
        rate,{(STREAM ? 24 : 1728){1'b0}},pcm,valid,rv,data,,,1'b0,1'b0,8'd0,,consume,
        management,last,head,missing,rejected,high,bad,drops,overruns,
        arrival,serve,level,late,duplicate);
    task fail;
        begin
            $display("FAIL rate=%0d mode=%0d cut=%0d tag=%0d valid=%b level=%0d lost=%0d drops=%0d bad=%0d",
                rate,mode,cut,cursor,valid,level,missing,drops,bad);
            $finish;
        end
    endtask
    task audio;
        input integer index;
        reg played;
        begin
            // Preamble 0..7, body 8..361, FCS 362..365. The next four
            // edges cover end-of-frame through the queue write.
            for(k=0;k<380;k=k+1) begin
                rv=k<366;
                data=rv ? packets[(2*r+index)*366+k] : 0;
                serve=index!=0 || mode==0 || (mode==1 ? k!=cut : k>cut);
                @(negedge clk);
            end
            if(management!==1 || bad!==0 || rejected!==0 || duplicate!==0 ||
                late!==0 || overruns!==0 || level>1 || high!==level) fail;
            tick=1; @(negedge clk); tick=0;
            if(valid!==0 && valid!==1) fail;
            if(level!==0 || (index==1 && !valid)) fail;
            played=valid;
            if(STREAM) repeat(3) @(negedge clk);
            for(i=0;i<72;i=i+1) begin
                wanted=played ? 1262674+cursor*41237+i*3181-8388608 : 0;
                if(STREAM) begin
                    if(pcm[23:0]!==wanted) fail;
                    @(negedge clk);
                end else if(pcm[24*i+:24]!==wanted) fail;
            end
            $display("RX %0d %0d %0d %0d %b %0d %0d %0d %0d",r,mode,cut,cursor,
                     played,high,missing,drops,arrival);
            cursor=cursor+1'b1;
        end
    endtask
    initial begin
        $readmemh("audio.hex",packets);
        $readmemh("arp.hex",arp);
        cases=0;
        for(r=0;r<3;r=r+1) for(mode=0;mode<3;mode=mode+1)
        for(cut=0;cut<(mode==0 ? 1 : 371);cut=cut+1) begin
            rst=1; rate=r; serve=0; tick=0; rv=0; cursor=3;
            repeat(4) @(negedge clk); rst=0;
            // Management must survive absence of an audio session.
            rv=1;
            for(k=0;k<72;k=k+1) begin data=arp[k]; @(negedge clk); end
            rv=0; repeat(12) @(negedge clk);
            if(!management || arrival!==0 || level!==0) fail;
            audio(0);
            repeat(STREAM ? 195 : 270) @(negedge clk);
            audio(1);
            consume=1;
            for(k=0;k<60;k=k+1) begin
                if(management!==1 || last!==(k==59) || head!==arp[k+8]) fail;
                @(negedge clk);
            end
            consume=0;
            if(management!==0) fail;
            cases=cases+1;
        end
        $display("PASS network_grant cases=%0d",cases);
        $finish;
    end
endmodule
