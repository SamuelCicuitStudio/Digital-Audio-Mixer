// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Ideal byte streams with the same deterministic flight delay both ways.
// Include the real insertion, receive, CRC and ownership logic.
module tb_flight;
    reg clk=0,rst=1,tick=0,dispatch=0,wr=0;
    reg [7:0] addr;
    reg [31:0] data_a,data_b;
    reg [63:0] now=0;
    wire [21:0] a,b;
    wire leader,follower;
    wire [71:0] mask_a,mask_b;
    wire [1727:0] xa,xb;
    wire [31:0] sa,sb;
    reg [2111:0] east,west;
    integer lag,t,n,fs,rate,period,expected_a,expected_g;
    integer first_byte,last_byte,rx_done,first_grant,last_grant,payload_limit,grant_limit;
    reg audio_ok,grant_ok;
    wire [10:0] from_a=lag==0?a[21:11]:east[11*(lag-1)+:11];
    wire [10:0] from_b=lag==0?b[10:0]:west[11*(lag-1)+:11];
    always #4 clk=~clk;
    always @(posedge clk)begin
        east<=rst ? 0 : {east[2100:0],a[21:11]};
        west<=rst ? 0 : {west[2100:0],b[10:0]};
    end
    system_group master(clk,rst,tick,dispatch,1'b1,1'b1,now,now,
        wr,addr,data_a,sa,12'd1,{264'd0,8'h31,now[15:0]},1'b0,1728'd0,
        {from_b,11'b0},a,leader,mask_a,xa,1'b1,1'b0);
    system_group peer(clk,rst,tick,dispatch,1'b1,1'b1,now,now,
        wr,addr,data_b,sb,12'd1,{264'd0,8'h32,now[15:0]},1'b0,1728'd0,
        {11'b0,from_a},b,follower,mask_b,xb,1'b1,1'b1);
    task fail;
        begin
            $display("FAIL flight rate=%0d lag=%0d t=%0d payload=%0d grant=%0d",fs,lag,t,payload_limit,grant_limit);
            $finish;
        end
    endtask
    task command;
        input [7:0] offset;
        input [31:0] left,right;
        begin
            wr=1;addr=offset;data_a=left;data_b=right;@(negedge clk);wr=0;
        end
    endtask
    initial begin
        if(!$value$plusargs("audio=%d",expected_a))expected_a=-1;
        if(!$value$plusargs("grant=%d",expected_g))expected_g=-1;
        for(rate=2;rate>=0;rate=rate-1)begin
            fs=48000<<rate;period=125000000/fs;
            payload_limit=-1;grant_limit=-1;
            for(lag=0;lag<=176;lag=lag+1)begin
                rst=1;now=0;tick=0;dispatch=0;repeat(4)@(negedge clk);rst=0;
                command(0,32'h000a000a,32'h000a000b);
                command(1,16,257);command(2,0,10);command(5,11,0);
                command(8,1,1);command(9,1,1);command(10,4,4);command(12,5,5);command(14,1,1);
                repeat(10)command(20,0,0);
                repeat(4)@(negedge clk);
                command(22,4,4);command(22,7,7);command(21,0,0);
                audio_ok=1;grant_ok=1;
                for(n=0;n<15;n=n+1)begin
                    now=n;
                    for(t=0;t<period;t=t+1)begin
                        tick=t==0;dispatch=t==3;
                        @(negedge clk);
                        if(lag==0 && n==13)begin
                            if(a[21] && a[20])begin
                                if(master.gateway_window)first_grant=t;
                                else first_byte=t;
                            end
                            if(a[21] && a[19])begin
                                if(master.gateway_window)last_grant=t;
                                else last_byte=t;
                            end
                            if(peer.to_b.accepted)rx_done=t;
                        end
                        if(t==7 && n>=11)begin
                            if(xb[23:0]!=={8'h31,n[15:0]-16'd1} || xa[311:288]!=={8'h32,n[15:0]-16'd1} ||
                               mask_a!==72'h1001 || mask_b!==72'h1001 || xa!==xb)audio_ok=0;
                            if(leader!==0 || follower!==1)grant_ok=0;
                        end
                    end
                end
                if(audio_ok && lag==payload_limit+1)payload_limit=lag;
                if(grant_ok && lag==grant_limit+1)grant_limit=lag;
                if(lag==0 && (!grant_ok || !audio_ok))fail;
            end
            $display("FLIGHT rate=%0d first=%0d last=%0d crc_ok=%0d grant_first=%0d grant_last=%0d audio_delay=%0d grant_delay=%0d",
                    fs,first_byte,last_byte,rx_done,first_grant,last_grant,payload_limit,grant_limit);
            if(last_byte-first_byte!=324 || last_grant-first_grant!=19 || rx_done<=last_byte ||
               (expected_a>=0 && payload_limit!=expected_a) || (expected_g>=0 && grant_limit!=expected_g))fail;
        end
        $display("PASS flight rates=3 delays=177 frames=7965");
        $finish;
    end
endmodule
