// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Check every rank, logical block and warm-up across two history wraps.
// The oracle computes each word from the absolute sample, without a queue.
module tb_prefetch;
    reg clk=0,rst=1,tick=0;
    reg [2:0] units,rank,id;
    reg [63:0] sample;
    reg [11:0] local_mask;
    reg [287:0] local_pcm;
    reg [71:0] host_mask;
    reg [1727:0] host_pcm;
    wire [71:0] present;
    wire [1727:0] pcm;
    wire aligned;
    integer u,r,k,n,i,cases=0;
    reg [63:0] wanted;
    reg expect_valid;
    reg event_rx=0,play=0,reset_queue=1;
    reg [63:0] cursor=0;
    wire [1727:0] playback;
    wire valid;
    wire [8:0] level;
    always #4 clk=~clk;
    link_path #(12,1) link(clk,rst,tick,32'd2,sample,16'd5,units,rank,id,
        local_mask,local_pcm,1'b0,1'b0,1'b0,8'd0,,,,,aligned,present,pcm,,,
        host_mask,host_pcm);
    playout #(72,8) queue(clk,reset_queue,play,cursor,event_rx,cursor,
        host_pcm,playback,valid,,,,level,,);
    function [23:0] word;
        input [63:0] stamp;
        input integer addr;
        input own;
        begin word={own,addr[6:0],stamp[15:0]}; end
    endfunction
    task fail;
        begin
            $display("FAIL prefetch units=%0d rank=%0d block=%0d n=%0d slot=%0d",u,r,k,n,i);
            $finish;
        end
    endtask

    initial begin
        sample=0;host_pcm=0;host_mask=0;local_mask=0;local_pcm=0;
        units=1;rank=0;id=0;
        repeat(4)@(negedge clk);
        // Accepted data on a disabled/reset edge must stay invisible.
        for(n=0;n<256;n=n+1)begin
            cursor=n;
            reset_queue=1;event_rx=1;host_pcm=~1728'd0;@(negedge clk);
            reset_queue=0;event_rx=0;play=1;@(negedge clk);
            if(valid!==0 || level!==0 || playback!==0)fail;
            cursor=cursor+1;play=0;event_rx=1;host_pcm={72{24'h550000+n[23:0]}};
            @(negedge clk);
            play=1;event_rx=0;@(negedge clk);
            if(valid!==1 || level!==0 || playback!==host_pcm)fail;
            play=0;
        end
        reset_queue=1;
        for(u=1;u<=6;u=u+1)for(r=0;r<u;r=r+1)for(k=0;k<6;k=k+1)begin
            rst=1;units=u;rank=r;id=k;
            repeat(3)@(negedge clk);
            rst=0;
            for(n=0;n<19;n=n+1)begin
                sample=64'hfffffffffffffff8+n;
                repeat(2)@(negedge clk);
                // Current words become valid only on dispatch. Mask every
                // other slot and put nonzero poison on absent positions.
                for(i=0;i<72;i=i+1)begin
                    host_mask[i]=(i/12!=k) && (sample[0]^i[0]);
                    host_pcm[24*i+:24]=word(sample,i,0);
                    if(i/12==k)begin
                        local_mask[i%12]=sample[0]^i[0];
                        local_pcm[24*(i%12)+:24]=word(sample,i,1);
                    end
                end
                tick=1;@(negedge clk);tick=0;
                wanted=sample-r;
                for(i=0;i<72;i=i+1)begin
                    expect_valid=(n>=r) && (wanted[0]^i[0]);
                    if(link.tx_present[i]!==expect_valid ||
                       link.tx_pcm[24*i+:24]!==(expect_valid ? word(wanted,i,i/12==k) : 24'd0)) fail;
                end
                wanted=sample-u+1;
                if(aligned!==(n>=u-1))fail;
                for(i=0;i<72;i=i+1)begin
                    expect_valid=(n>=u-1) && (wanted[0]^i[0]);
                    if(present[i]!==expect_valid ||
                       pcm[24*i+:24]!==(expect_valid ? word(wanted,i,i/12==k) : 24'd0))fail;
                end
                host_pcm=0;local_pcm=0;host_mask=0;local_mask=0;
                repeat(329)@(negedge clk);
                cases=cases+1;
            end
        end
        if(cases!=2394)fail;
        $display("PASS prefetch layouts=126 frames=2394 word_checks=344736 reset_writes=256");
        $finish;
    end
endmodule
