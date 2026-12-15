// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One complete FPGA. Cut only the external USB-controller connection.
// A separate checker decodes both TDM buses, including the interrupted words.
module tb_usb_resume;
    reg clk=0,rst=1,tick=0,wr=0,attached=1,adc_clk=0,usb_clk=0,fs=0;
    reg [1:0] adc=0,usb=0;
    reg [15:0] addr;
    reg [31:0] data,digest,job,cfg[0:758];
    reg [11:0] mask;
    wire [1:0] dac,capture;
    wire ready,enabled;
    reg [511:0] speaker,recording;
    reg [159:0] base_adc;
    reg paused;
    integer rate,inputs,n,t,row,k,frac,residue,period,p,seq,bitno,lane,slot;
    integer fd,clocks,edges,discards,seen;
    reg [31:0] mic,player;

    always #4 clk=~clk;
    betty_system dut(
        .clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
        .attached(attached),.wr(wr),.addr(addr),.data(data),.audio_ready(ready),
        .usb_enabled(enabled),.adc_clk(adc_clk),.usb_clk(usb_clk),.adc_fs(fs),
        .usb_fs(fs),.adc_in(adc),.usb_in(usb),.dac_out(dac),.usb_out(capture),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),
        .mgmt_byte(8'd0),.consume(1'b0),.network_up(1'b0),.host_session(1'b0));

    task fail;
        input [8*28-1:0] reason;
        begin
            $display("FAIL resume %s rate=%0d in=%0d tick=%0d cycle=%0d",
                reason,48000<<rate,inputs,n,t);
            $finish;
        end
    endtask
    task put;
        input [15:0] regno;
        input [31:0] value;
        begin
            addr=regno;data=value;wr=1;@(negedge clk);wr=0;
        end
    endtask
    task term;
        input integer src,weight;
        input last;
        begin
            job=(last ? 32'h04000000 : 0) | (src<<18) | (weight*2048);
            put(2305,job);
            digest={digest[26:0],digest[31:27]}^job;
        end
    endtask
    task configure;
        begin
            mask=(1<<inputs)-1;
            put(0,(rate<<18)|mask);
            for(k=0;k<585;k=k+1)put(1024+k,cfg[k]);
            put(2048,0);put(2304,0);digest=32'h42545901;
            for(row=0;row<14;row=row+1)begin
                if(row>=2 && row<2+inputs)term(0,0,1);
                else begin
                    for(k=0;k<inputs;k=k+1)begin
                        if(row<2)term(k,k%2==row ? 2 : 1,inputs==6 && k==inputs-1);
                        else term(k,k==row-2-inputs ? 6 : 1,0);
                    end
                    // In 6/6 Main is entirely local. In 8/4 Main also
                    // hears USB returns 11 and 12. Each AUX has its own return.
                    if(row>=2)term(24+row-2-inputs,2,1);
                    else if(inputs==8)term(34+row,2,1);
                end
            end
            put(2306,digest);
        end
    endtask
    function [23:0] pcm;
        input play;
        input integer sample,channel;
        integer value;
        begin
            value=90001+sample*1031+channel*7951+play*1200000;
            pcm=(sample[0]^channel[0]^play) ? -value : value;
        end
    endfunction
    task exchange;
        begin
            fs=p==255;
            bitno=31-p%32;
            for(lane=0;lane<2;lane=lane+1)begin
                slot=8*lane+p/32;
                mic={pcm(0,seq,slot),8'ha5};
                player={pcm(1,seq,slot),8'h5a};
                adc[lane]=mic[bitno];
                usb[lane]=player[bitno];
                speaker[256*lane+255-edges]=dac[lane];
                // When no serial edge exists no word reaches the controller.
                recording[256*lane+255-edges]=paused ? 0 : capture[lane];
            end
            edges=edges+1;
            if(fs)seq=seq+1;
            p=(p+1)%256;
        end
    endtask
    initial begin
        $readmemh("system.cfg",cfg);
        fd=$fopen("wires.log","w");
        if(!fd)fail("trace file");
        seen=0;
        for(rate=0;rate<2;rate=rate+1)for(inputs=6;inputs<=8;inputs=inputs+2)begin
            rst=1;attached=1;tick=0;adc_clk=0;usb_clk=0;fs=0;wr=0;adc=0;usb=0;
            repeat(6)@(negedge clk);rst=0;
            configure;
            p=8;residue=0;frac=0;seq=0;
            for(n=0;n<68;n=n+1)begin
                attached=!((n>=14 && n<20) || (n>=32 && n<38));
                paused=(n>=32 && n<38) || (n>=50 && n<56);
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                clocks=0;edges=0;discards=0;
                for(t=0;t<period;t=t+1)begin
                    tick=t==0;
                    frac=frac+512;
                    if(frac>=period)begin
                        frac=frac-period;#1;
                        if(!adc_clk)begin
                            exchange;
                            #1;adc_clk=1;
                            if(!paused)begin usb_clk=1;clocks=clocks+1;end
                        end else begin adc_clk=0;usb_clk=0;end
                    end
                    @(negedge clk);
                    if(!attached && (enabled!==0 || capture!==0))fail("detached capture");
                    if(dut.controller.discard)discards=discards+1;
                end
                if(n==8)base_adc=dut.adc_counts;
                if(edges!=256 || clocks!=(paused ? 0 : 256))fail("serial clock");
                if(n>=9)begin
                    if(ready!==1 || dut.have_adc!==1 || dut.adc_counts!==base_adc ||
                       dut.mixer.error!==0 || dut.mixer.misses!==0 ||
                       dut.inputs!==mask || dut.join_group!==0)fail("local state");
                    $fdisplay(fd,"%0d %0d %0d %0d %0d %0d %0d %0d %0d %040h %0128h %0128h",
                        48000<<rate,inputs,n,attached,clocks,enabled,dut.have_usb,
                        discards,dut.mixer.high_water,dut.usb_counts,recording,speaker);
                    seen=seen+1;
                end
            end
            $display("RESUME rate=%0d inputs=%0d frames=59",48000<<rate,inputs);
        end
        $fclose(fd);
        if(seen!=236)fail("coverage");
        $display("PASS usb_resume cases=4 interruptions=12 frames=236");
        $finish;
    end
endmodule
