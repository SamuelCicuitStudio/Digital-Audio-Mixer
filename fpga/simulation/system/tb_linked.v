// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Two complete integrated boxes. A supplies timing, B serves the PC.
// Exercise both directions of LINK, direct USB and UDP in one transaction.
module tb_linked;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr;
    reg [31:0] da,db,digest,job;
    reg bclk=0,fs=0;
    reg [1:0] mic_a=0,mic_b=0,usb=0;
    wire [21:0] a,b;
    wire [1:0] dac_a,dac_b,ua,ub;
    wire [31:0] sa,sb;
    wire tv_a,tv_b,ready_a,ready_b,en_a,en_b;
    wire [7:0] txa,txb;
    reg rv=0;
    reg [7:0] din;
    reg [31:0] cfg[0:758];
    reg [7:0] ethernet[0:21959];
    integer rate,i,n,t,p,frac,period,bytes,checked,row;
    reg [23:0] prev;
    always #4 clk=~clk;
    betty_system left(clk,rst,tick,1'b0,1'b1,1'b1,wr,addr,da,sa,
        bclk,fs,bclk,fs,mic_a,usb,dac_a,ua,{b[10:0],11'b0},a,1'b0,8'd0,tv_a,txa,
        1'b0,1'b0,8'd0,,1'b0,,,,ready_a,en_a,1'b1,1'b0);
    betty_system right(clk,rst,tick,1'b0,1'b1,1'b1,wr,addr,db,sb,
        bclk,fs,bclk,fs,mic_b,usb,dac_b,ub,{11'b0,a[21:11]},b,rv,din,tv_b,txb,
        1'b0,1'b0,8'd0,,1'b0,,,,ready_b,en_b,1'b1,1'b1);
    task fail;
        begin
            $display("FAIL linked rate=%0d frame=%0d t=%0d bytes=%0d gateway=%b%b usb=%b%b ready=%b%b",
                rate,n,t,bytes,left.owner,right.owner,en_a,en_b,ready_a,ready_b);
            $display("left=%h right=%h want=%h a=%h b=%h",left.outputs,
                right.outputs,prev,left.active,right.active);
            $finish;
        end
    endtask
    task put;
        input [15:0] address;
        input [31:0] left_data,right_data;
        begin
            addr=address; da=left_data; db=right_data; wr=1;
            @(negedge clk); wr=0;
        end
    endtask
    task setup;
        begin
            put(512,32'h000a000a,32'h000a000b);
            put(513,16,257); put(514,0,10); put(517,11,0);
            put(520,1,1); put(521,1,1); put(522,4,4); put(524,5,5);
            put(526,1,1); put(536,64,64);
            put(0,1048639+(rate<<18),1048639+(rate<<18));
            repeat(10) put(532,0,0);
            for(i=0;i<585;i=i+1) put(1024+i,cfg[i],cfg[i]);
            put(2048,0,0);
            put(534,4,4); put(534,7,7); put(533,0,0);
            put(2304,0,0);
            digest=32'h42545901;
            for(i=0;i<14;i=i+1) begin
                // Main L/R get unit A/B mic 1. FLEX 7 receives the delayed
                // host return in LINK slot 6. FLEX 8 gets local USB channel 1.
                case(i)
                    0: row=36;
                    1: row=48;
                    8: row=42;
                    9: row=24;
                    default: row=12;
                endcase
                job=32'h04008000 | (row<<18);
                put(2305,job,job);
                digest={digest[26:0],digest[31:27]}^job;
            end
            put(2306,digest,digest);
        end
    endtask
    initial begin
        $readmemh("linked.cfg",cfg);
        $readmemh("linked.net",ethernet);
        checked=0;
        for(rate=0;rate<3;rate=rate+1) begin
            rst=1; wr=0; tick=0; bclk=0; fs=0;
            repeat(6) @(negedge clk); rst=0;
            setup;
            frac=0; p=8; period=125000000/(48000<<rate);
            for(n=0;n<20;n=n+1) begin
                bytes=0;
                prev=1262674+(n-1)*41237+6*3181-8388608;
                for(t=0;t<period;t=t+1) begin
                    tick=t==0;
                    rv=t<366;
                    if(rv) din=ethernet[(rate*20+n)*366+t];
                    frac=frac+512;
                    if(frac>=period) begin
                        frac=frac-period; #1;
                        if(!bclk) begin
                            fs=p==255;
                            mic_a=p%32==3 ? 1 : 0;
                            mic_b=p%32==2 ? 1 : 0;
                            usb=(p%32==3 || p%32==2) ? 1 : 0;
                            p=(p+1)%256;
                            #1; bclk=1;
                        end else bclk=0;
                    end
                    @(negedge clk);
                    if(tv_a || (en_a && en_b)) fail;
                    if(tv_b) begin
                        // Ethernet preamble + frame headers occupy 74 bytes.
                        if(n>=14 && ((bytes==74 && txb!==8'h10) ||
                           (bytes==122 && txb!==8'h20))) fail;
                        bytes=bytes+1;
                    end
                end
                if(n>=14) begin
                    if(!ready_a || !ready_b || en_a || !en_b || bytes!=366 ||
                        left.group.elected!==10 || right.group.elected!==10 ||
                        left.group.err_b || right.group.err_a || right.bad ||
                        left.mixer.misses || right.mixer.misses ||
                        left.outputs[335:288]!==48'h200000100000 ||
                        right.outputs[335:288]!==48'h200000100000 ||
                        left.outputs[167:144]!==prev || right.outputs[167:144]!==prev ||
                        left.outputs[191:168]!==0 || right.outputs[191:168]!==24'h300000) fail;
                    checked=checked+1;
                end
            end
        end
        $display("PASS linked units=2 rates=3 checked=%0d clock=A pc=B local_usb=B remote_return=1",checked);
        $finish;
    end
endmodule
