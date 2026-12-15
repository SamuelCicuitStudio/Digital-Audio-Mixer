// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One BETTY. Input 1 is a vocal. Input 2 models the line output of an
// upstream processor. Four local monitor sends and a fixed stereo Main.
// Modes: recording throughout, standalone with no host, loss of both hosts.
// Probe the external digital boundaries. No hierarchical audio observations.
module tb_live_recording;
    reg clk=0,rst=1,tick=0,wr=0,serial=0,fs=0,mute=0;
    reg [15:0] addr=0;
    reg [31:0] data=0,cfg[0:1169],job,digest,word_in;
    reg [1:0] mic=0;
    wire [1:0] dac,recording;
    wire enabled,ready,tx_valid;
    wire [7:0] tx_data;
    reg online=0;
    integer mode,rate,i,t,n,period,residue,acc,p,lane,slot,seq,bits,bytes,fd;
    reg [511:0] usb,analog;
    reg [2927:0] packet;
    always #4 clk=~clk;
    betty_system dut(
        .clk(clk),.rst(rst),.tick(tick),.mute(mute),.heartbeat(online),
        .attached(online),.wr(wr),.addr(addr),.data(data),.audio_ready(ready),
        .usb_enabled(enabled),.adc_clk(serial),.usb_clk(online && serial),.adc_fs(fs),
        .usb_fs(online && fs),.adc_in(mic),.usb_in(2'b0),.dac_out(dac),.usb_out(recording),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),
        .mgmt_byte(8'd0),.consume(1'b0),.network_up(online),.host_session(online),
        .tx_valid(tx_valid),.tx_data(tx_data));
    task put;
        input [15:0] regno;
        input [31:0] arg;
        begin
            addr=regno;data=arg;wr=1;@(negedge clk);wr=0;
        end
    endtask
    task term;
        input integer src,weight;
        input last;
        begin
            job=(last ? 32'h04000000 : 0) | (src<<18) | weight;
            put(2305,job);
            digest={digest[26:0],digest[31:27]}^job;
        end
    endtask
    task scene;
        begin
            put(0,(rate<<18)|255);
            for(i=0;i<585;i=i+1)put(1024+i,cfg[585*rate+i]);
            put(2048,0);
            put(2304,0);digest=32'h42545901;
            term(12,32768,1);           // vocal with EQ and dynamics on Main L
            term(12,16384,1);           // same strip, half level on Main R
            repeat(8)term(0,0,1);       // FLEX 1..8 are inputs
            term(0,32768,1);            // dry vocal on AUX 1
            term(12,8192,1);            // processed vocal at a quarter on AUX 2
            term(0,16384,0);term(1,16384,1); // pre-strip vocal and line input on AUX 3
            term(1,32768,1);            // upstream line signal alone on AUX 4
            put(2306,digest);
        end
    endtask
    task transfer;
        integer x;
        begin
            fs=p==255;
            for(lane=0;lane<2;lane=lane+1)begin
                slot=lane*8+p/32;
                x=720001+slot*31949+seq*21337;
                if((seq+slot)%4==1 || (seq+slot)%4==2)x=-x;
                word_in={x[23:0],8'ha5};
                mic[lane]=word_in[31-p%32];
                usb[511-256*lane-p]=recording[lane];
                analog[511-256*lane-p]=dac[lane];
            end
            bits=bits+1;
            if(fs)begin
                if(seq>=8)begin
                    if(mode==0)$fdisplay(fd,"A %0d %0d %0128h %0128h",rate,seq,usb,analog);
                    else $fdisplay(fd,"M %0d %0d %0d %0d %0128h",mode,rate,seq,online,analog);
                end
                seq=seq+1;
            end
            p=(p+1)%256;
        end
    endtask
    initial begin
        $readmemh("voice.hex",cfg);
        fd=$fopen("capture.log","w");
        if(!fd)begin $display("FAIL trace");$finish;end
        for(mode=0;mode<3;mode=mode+1)
        for(rate=0;rate<2;rate=rate+1)begin
            online=mode!=1;
            rst=1;tick=0;wr=0;serial=0;fs=0;mute=0;mic=0;
            repeat(6)@(negedge clk);rst=0;
            scene;
            p=8;seq=0;residue=0;acc=0;
            for(n=0;n<32;n=n+1)begin
                // Cut service while an active TDM word is already underway.
                // ADC clocks and data continue. No post-setup writes.
                if(mode==2 && n==12)online=0;
                mute=n>=16 && n<20;
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                bits=0;bytes=0;packet=0;
                for(t=0;t<period;t=t+1)begin
                    tick=t==0;
                    acc=acc+512;
                    if(acc>=period)begin
                        acc=acc-period;#1;
                        if(!serial)begin transfer;#1;serial=1;end
                        else serial=0;
                    end
                    @(negedge clk);
                    if(!online && (recording!==0 || tx_valid!==0))begin
                        $display("FAIL host active mode=%0d n=%0d t=%0d",mode,n,t);
                        $finish;
                    end
                    if(tx_valid)begin
                        packet={packet[2919:0],tx_data};
                        bytes=bytes+1;
                    end
                end
                if(n>=8)begin
                    if(ready!==1 || enabled!==online || bits!=256 || bytes!=(online ? 366 : 0) ||
                       dut.mixer.error!==0 || dut.mixer.misses!==0)begin
                        $display("FAIL rate=%d tick=%d ready=%b enabled=%b bits=%d bytes=%d",rate,n,ready,enabled,bits,bytes);
                        $finish;
                    end
                    if(mode==0)$fdisplay(fd,"N %0d %0d %0732h",rate,n,packet);
                end
            end
        end
        $fclose(fd);
        $display("PASS live_recording rates=2 modes=3 ticks=192");
        $finish;
    end
endmodule
