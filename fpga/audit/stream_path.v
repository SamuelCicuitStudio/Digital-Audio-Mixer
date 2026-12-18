// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Differential check of the integrated one-word path against the parallel
// profile. Exercise wraparound, all valid ranks and both rejected and
// missing traffic. Compare control outputs every clock and all PCM slots.
module tb_stream_path;
    reg clk=0,rst=1,tick=0,start=0;
    always #4 clk=~clk;
    reg [2:0] units,rank,id;
    reg [63:0] sample;
    reg [71:0] hosts,upstream;
    reg [11:0] local_mask;
    reg [287:0] local_pcm;
    reg [1727:0] host_pcm,remote;
    reg [23:0] host_word;
    wire v,f,l,over;
    wire [7:0] byte_in;
    wire [7:0] d0,d1;
    wire v0,f0,l0,v1,f1,l1,a0,a1;
    wire [71:0] m0,m1;
    wire [1727:0] p0;
    wire [23:0] p1;
    wire [31:0] lost0,lost1,err0,err1;
    integer n,t,k,u,r,frames=0,words=0,bytes=0;
    wire rx_valid=v && n!=8 && !(n==10 && t==65);
    wire [7:0] rx_byte=byte_in ^ ((n==6 && t==127) ? 8'h40 : 8'd0);
    link_tx source(clk,rst,start,32'd4,sample-rank+64'd1,16'd1,
        upstream,remote,v,f,l,byte_in,over);
    link_path #(12,1) control(clk,rst,tick,32'd4,sample,16'd1,units,rank,id,
        local_mask,local_pcm,rx_valid,f,l,rx_byte,v0,f0,l0,d0,a0,m0,p0,
        lost0,err0,hosts,host_pcm);
    link_stream stream(clk,rst,tick,32'd4,sample,16'd1,units,rank,id,
        local_mask,local_pcm,rx_valid,f,l,rx_byte,v1,f1,l1,d1,a1,m1,p1,
        lost1,err1,hosts,host_word);
    task fail;
        begin
            $display("FAIL stream units=%0d rank=%0d sample=%0d t=%0d tx=%h/%h mask=%h/%h errors=%d/%d",
                u,r,n,t,d0,d1,m0,m1,err0,err1);
            $finish;
        end
    endtask
    initial begin
        for(u=1;u<=6;u=u+1) for(r=0;r<u;r=r+1) begin
            units=u; rank=r; id=(r+2)%6;
            rst=1; tick=0; start=0;
            repeat(4) @(negedge clk);
            rst=0;
            for(n=0;n<16;n=n+1) begin
                sample=64'hfffffffffffffff8+n;
                local_mask=$random;
                hosts={$random,$random,$random};
                upstream={$random,$random,$random};
                for(k=0;k<72;k=k+1) begin
                    host_pcm[24*k+:24]=$random;
                    remote[24*k+:24]=$random;
                    if(k<12) local_pcm[24*k+:24]=$random;
                end
                for(t=0;t<651;t=t+1) begin
                    tick=t==3; start=t==4;
                    host_word=t>=4 && t<76 ? host_pcm[24*(t-4)+:24] : 24'hxxxxxx;
                    if({v0,f0,l0,a0,m0,lost0,err0}!=={v1,f1,l1,a1,m1,lost1,err1}) fail;
                    if(v0) begin
                        if(d0!==d1 || ^d1===1'bx) fail;
                        bytes=bytes+1;
                    end
                    if(t>=9 && t<81) begin
                        if(p0[24*(t-9)+:24]!==p1 || ^p1===1'bx) fail;
                        words=words+1;
                    end
                    @(negedge clk);
                end
                frames=frames+1;
            end
            if(err1!=2 || (rank!=0 && lost1<3)) fail;
        end
        if(frames!=336 || words!=24192 || bytes!=109200) fail;
        $display("PASS stream frames=%0d slots=%0d bytes=%0d",frames,words,bytes);
        $finish;
    end
endmodule
