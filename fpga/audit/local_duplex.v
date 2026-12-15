// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Integrated local USB-controller TDM and converter paths, no external USB IP.
// Distinct tagged PCM samples on every wire, including unused receive slots.
module tb_local_duplex;
    reg clk=0,rst=1,tick=0,wr=0,serial=0,fs=0;
    reg attached=1;
    reg [15:0] addr;
    reg [31:0] data,job,digest;
    reg [1:0] adc=0,usb=0;
    reg [31:0] cfg[0:758];
    wire [1:0] dac,usb_tx;
    wire ready,enabled;
    integer i,n,t,p,rate,period,frac,residue,mode,frame,checks;
    integer input_count,slot,bitno,k;
    reg [11:0] mask;
    reg [159:0] usb_start,adc_start;
    reg [23:0] expected,observed;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(tick),.mute(1'b0),
        .heartbeat(1'b1),.attached(attached),.wr(wr),.addr(addr),.data(data),
        .audio_ready(ready),.usb_enabled(enabled),
        .adc_clk(serial),.usb_clk(serial),.adc_fs(fs),.usb_fs(fs),
        .adc_in(adc),.usb_in(usb),.dac_out(dac),.usb_out(usb_tx),.link_in(22'd0),
        .rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),.mgmt_byte(8'd0),
        .consume(1'b0),.network_up(1'b0),.host_session(1'b0));

    function [23:0] sample;
        input playback;
        input integer seq,channel;
        begin
            // Alternate signs, exercise every payload byte and the low bit.
            sample={seq[0]^channel[0]^playback,playback,channel[3:0],seq[5:0],
                    seq[5:0]^6'h2d,channel[3:0]^4'hb,playback,seq[0]^playback};
        end
    endfunction
    task fail;
        input [8*20-1:0] what;
        begin
            $display("FAIL %s Hz=%0d inputs=%0d n=%0d frame=%0d slot=%0d bit=%0d want=%h got=%h",
                what,48000<<rate,input_count,n,frame,slot,p,expected,observed);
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
    // Two local stage scenes. Six pre-fader inputs also go to the computer.
    // One scene adds a different computer return to each AUX. The other
    // keeps all eight analog outputs live when the USB session drops.
    function [23:0] live_mix;
        input integer seq,row;
        integer ch,value,weight,total;
        begin
            total=0;
            for(ch=0;ch<6;ch=ch+1)begin
                value=$signed(sample(0,seq,ch));
                if(row<2)weight=ch%2==row ? 3 : 1;
                else weight=ch==row-8 ? 8 : 1;
                total=total+weight*value;
            end
            if(mode==3 && row>=8)begin
                value=$signed(sample(1,seq,row-8));
                total=total+2*value;
            end
            // Gains are multiples of 1/16. Round to nearest, ties to even.
            value=total>>>4;
            if(total[3] && ((|total[2:0]) || value[0]))value=value+1;
            live_mix=value[23:0];
        end
    endfunction
    task route;
        input integer src,coefficient;
        input last;
        begin
            job=(last ? 32'h04000000 : 0)|(src<<18)|coefficient;
            put(2305,job);
            digest={digest[26:0],digest[31:27]}^job;
        end
    endtask
    task exchange;
        integer lane;
        reg [31:0] a,u;
        begin
            // TDM8. One bit of advance on FS, MSB first, 24+8 per slot.
            fs=p==255;
            bitno=31-p%32;
            for(lane=0;lane<2;lane=lane+1)begin
                slot=8*lane+p/32;
                a={sample(0,frame,slot),8'ha5};
                u={sample(1,frame,slot),8'h5a};
                adc[lane]=a[bitno];
                usb[lane]=u[bitno];
                // Fixed three frame delay with the tick eight BCLKs past FS.
                if(frame>=10 && frame<42)begin
                    a=attached && slot<input_count ? {sample(0,frame-3,slot),8'd0} : 0;
                    u=0;
                    if(slot>=input_count && slot<12)u={sample(1,frame-3,slot),8'd0};
                    if(slot>=12 && slot<14)u={sample(1,frame-3,slot-12),8'd0};
                    if(mode>=3 && slot>=6 && slot<14)
                        u={live_mix(frame-3,slot>=12 ? slot-12 : slot+2),8'd0};
                    expected=a[bitno];observed=usb_tx[lane];
                    if(observed!==expected)fail("capture pin");
                    expected=u[bitno];observed=dac[lane];
                    if(observed!==expected)fail("converter pin");
                    checks=checks+1;
                end
            end
            if(fs)frame=frame+1;
            p=(p+1)%256;
        end
    endtask
    initial begin
        $readmemh("system.cfg",cfg);
        for(rate=0;rate<2;rate=rate+1)for(mode=0;mode<5;mode=mode+1)begin
            attached=1;
            input_count=mode==0 ? 12 : mode==1 ? 8 : mode==2 ? 0 : 6;
            mask=(1<<input_count)-1;
            rst=1;tick=0;serial=0;fs=0;wr=0;adc=0;usb=0;
            repeat(6)@(negedge clk);rst=0;
            put(0,(rate<<18)|mask);
            for(i=0;i<585;i=i+1)put(1024+i,cfg[i]);
            put(2048,0);
            // Modes 0..2 route USB 1 and 2 to Main and 1..12 to FLEX.
            // Modes 3..4 exercise Main plus six different stage mixes.
            put(2304,0);digest=32'h42545901;
            for(i=0;i<14;i=i+1)begin
                if(mode<3)route(24+(i<2 ? i : i-2),32768,1);
                else if(i>=2 && i<8)route(0,0,1);
                else begin
                    for(k=0;k<6;k=k+1)begin
                        if(i<2)route(k,k%2==i ? 6144 : 2048,k==5);
                        else route(k,k==i-8 ? 16384 : 2048,k==5 && mode==4);
                    end
                    if(i>=8 && mode==3)route(24+i-8,4096,1);
                end
            end
            put(2306,digest);
            p=8;residue=0;frac=0;frame=0;checks=0;
            for(n=0;n<42;n=n+1)begin
                if(mode==4 && n==26)attached=0;
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                for(t=0;t<period;t=t+1)begin
                    tick=t==0;
                    frac=frac+512;
                    if(frac>=period)begin
                        frac=frac-period; #1;
                        if(!serial)begin
                            exchange;
                            #1;serial=1;
                        end else serial=0;
                    end
                    @(negedge clk);
                end
                if(n==9)begin usb_start=dut.usb_counts;adc_start=dut.adc_counts;end
                if(n>=10)begin
                    if(enabled!==attached || ready!==1 || dut.mixer.error!==0 ||
                       dut.mixer.misses!==0 || dut.inputs!==mask ||
                       (attached && dut.have_usb!==1) || dut.have_adc!==1)fail("state");
                    if(dut.usb_counts!==usb_start || dut.adc_counts!==adc_start)fail("queue or framing");
                    if(mode<3)for(slot=0;slot<12;slot=slot+1)begin
                        expected=sample(1,n-1,slot);
                        observed=dut.mixer.outputs[24*(slot+2)+:24];
                        if(observed!==expected)fail("USB to mixer");
                    end
                end
            end
            if(checks!=32*512)fail("wire coverage");
            if(mode>=3)$display("STAGE rate=%0d FLEX_in=6 AUX=6 main=2 returns=%0d detach=%0d frames=32 bits_per_output=%0d",
                     48000<<rate,mode==3 ? 6 : 0,mode==4 ? 1 : 0,checks);
            else $display("DUPLEX rate=%0d FLEX_in=%0d playback_rows=12 frames=32 bits_per_output=%0d",
                     48000<<rate,input_count,checks);
        end
        $display("PASS local_duplex cases=10");
        $finish;
    end
endmodule
