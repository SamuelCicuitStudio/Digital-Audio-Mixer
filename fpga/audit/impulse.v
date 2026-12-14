// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One converter and USB-controller model. Tag equal bits of one input
// impulse and all output words with a continuous serial-clock index.
module tb_impulse;
    reg clk=0,rst=1,tick=0,wr=0,serial=0,fs=0;
    reg [15:0] addr;
    reg [31:0] data,job,digest;
    reg [1:0] adc=0,usb=0;
    reg [31:0] cfg[0:758];
    wire [1:0] dac,usb_tx;
    wire ready,enabled;
    integer i,n,t,p,b,rc,rate,period,frac,residue,origin;
    integer cursor,raw,wet,aux,record,play,local_tick,conclusion,checks;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(tick),.mute(1'b0),
        .heartbeat(1'b1),.attached(1'b1),.wr(wr),.addr(addr),.data(data),
        .audio_ready(ready),.usb_enabled(enabled),
        .adc_clk(serial),.usb_clk(serial),.adc_fs(fs),.usb_fs(fs),
        .adc_in(adc),.usb_in(usb),.dac_out(dac),.usb_out(usb_tx),.link_in(22'd0),
        .rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),.mgmt_byte(8'd0),
        .consume(1'b0),.network_up(1'b0),.host_session(1'b0));
    task fail;
        begin
            $display("FAIL impulse rate=%0d n=%0d p=%0d cursor=%0d origin=%0d raw=%0d wet=%0d aux=%0d record=%0d play=%0d",
                rate,n,p,cursor,origin,raw,wet,aux,record,play);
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
    task observe;
        begin
            // Input #1 and USB playback #1 have the same single set bit.
            adc=0;usb=0;fs=p==255;
            if(n==35 && p==1)begin
                origin=cursor;
                adc=1;usb=1;
            end
            if(n>=6)begin
                if(^dac===1'bx || ^usb_tx===1'bx || usb_tx[1])fail;
                if(dac[1])begin
                    if(p==129 && raw<0)raw=cursor-origin;
                    else if(p==161 && wet<0)wet=cursor-origin;
                    else fail;
                end
                if(dac[0])begin
                    if(p==193 && aux<0)aux=cursor-origin;
                    else if(p==225 && play<0)play=cursor-origin;
                    else fail;
                end
                if(usb_tx[0])begin
                    if(p==1 && record<0)record=cursor-origin;
                    else fail;
                end
            end
            cursor=cursor+1;
            p=(p+1)%256;
        end
    endtask
    initial begin
        $readmemh("system.cfg",cfg);
        checks=0;
        for(rate=0;rate<3;rate=rate+1)for(b=0;b<2;b=b+1)begin
            rst=1;tick=0;serial=0;fs=0;wr=0;adc=0;usb=0;
            repeat(6)@(negedge clk);rst=0;
            put(0,(rate<<18)+63);put(11,b);
            for(i=0;i<585;i=i+1)put(1024+i,cfg[i]);
            put(2048,0);
            put(2304,0);digest=32'h42545901;
            for(i=0;i<14;i=i+1)begin
                // Main L raw and R processed. FLEX 7 processed, 8 USB.
                job=32'h04008000|((i==0?0:i==1||i==8?12:i==9?24:1)<<18);
                put(2305,job);
                digest={digest[26:0],digest[31:27]}^job;
            end
            put(2306,digest);
            cursor=0;p=8;residue=0;frac=0;origin=-1;
            raw=-1;wet=-1;aux=-1;record=-1;play=-1;local_tick=-1;conclusion=-1;
            for(n=0;n<43;n=n+1)begin
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                for(t=0;t<period;t=t+1)begin
                    tick=t==0;
                    frac=frac+512;
                    if(frac>=period)begin
                        frac=frac-period; #1;
                        if(!serial)begin
                            observe;
                            #1;serial=1;
                        end else serial=0;
                    end
                    @(negedge clk);
                    if(t==3 && dut.raw[23:0]==24'h400000)local_tick=n;
                    if(local_tick==n && ready && conclusion<0)conclusion=t+1;
                end
                if(n>=6 && (enabled!==1 || ready!==1 || dut.mixer.error!==0 || dut.mixer.misses!==0))fail;
            end
            $display("IMPULSE rate=%0d bypass=%0d received=%0d complete=%0d raw=%0d wet=%0d aux=%0d record=%0d play=%0d",
               48000<<rate,b,local_tick,conclusion,raw,wet,aux,record,play);
            if(origin<0 || raw<0 || wet!=raw+32 || aux!=raw+64 || record!=raw-128 ||
               play!=raw+96 || local_tick!=37 || conclusion<0)fail;
            checks=checks+1;
        end
        $display("PASS impulse cases=%0d",checks);
        $finish;
    end
endmodule
