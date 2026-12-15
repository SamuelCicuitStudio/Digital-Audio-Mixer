// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Integrated digital boundary. Computer and converters use ideal TDM clocks.
// The original scene contains two sends. Remove only the drummer's return
// with a scheduled bank change while the DAW and the local sources continue.
module tb_daw_sends;
    reg clk=0,rst=1,tick=0,wr=0,serial=0,fs=0;
    reg [15:0] addr=0;
    reg [31:0] data=0,cfg[0:1169];
    reg [47:0] commands[0:40];
    reg [511:0] inputs[0:31],playback[0:31],recording,output_frame;
    reg [1:0] mic=0,host=0;
    wire [1:0] dac,capture;
    wire ready,enabled;
    integer rate,n,t,i,p,lane,offset,residue,period,acc,bits,fd;
    always #4 clk=~clk;
    betty_system dut(
        .clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
        .attached(1'b1),.wr(wr),.addr(addr),.data(data),.audio_ready(ready),
        .usb_enabled(enabled),.adc_clk(serial),.usb_clk(serial),.adc_fs(fs),
        .usb_fs(fs),.adc_in(mic),.usb_in(host),.dac_out(dac),.usb_out(capture),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),
        .mgmt_byte(8'd0),.consume(1'b0),.network_up(1'b0),.host_session(1'b0));
    task put;
        input [15:0] number;
        input [31:0] arg;
        begin
            addr=number;data=arg;wr=1;@(negedge clk);wr=0;
        end
    endtask
    initial begin
        $readmemh("voice.hex",cfg);
        $readmemh("commands.hex",commands);
        $readmemh("inputs.hex",inputs);
        $readmemh("playback.hex",playback);
        fd=$fopen("capture.log","w");
        if(!fd)begin $display("FAIL trace");$finish;end
        for(rate=0;rate<2;rate=rate+1)begin
            rst=1;tick=0;serial=0;fs=0;wr=0;mic=0;host=0;
            repeat(6)@(negedge clk);rst=0;
            put(0,(rate<<18)|255);
            for(i=0;i<585;i=i+1)put(1024+i,cfg[585*rate+i]);
            put(2048,0);
            for(i=0;i<20;i=i+1)put(commands[i][47:32],commands[i][31:0]);
            p=8;residue=0;acc=0;
            for(n=0;n<32;n=n+1)begin
                residue=residue+125000000;
                period=residue/(48000<<rate);
                residue=residue%(48000<<rate);
                bits=0;
                for(t=0;t<period;t=t+1)begin
                    tick=t==0; wr=0;
                    if(n==6 && t>=8 && t<28)begin
                        wr=1;{addr,data}=commands[20+t-8];
                    end
                    if(n==7 && t==8)begin
                        wr=1;{addr,data}=commands[40];
                    end
                    acc=acc+512;
                    if(acc>=period)begin
                        acc=acc-period; #1;
                        if(!serial)begin
                            fs=p==255;
                            for(lane=0;lane<2;lane=lane+1)begin
                                offset=511-256*lane-p;
                                // First eight bits of the next word arrive
                                // before each tick. Frame 0 is discarded.
                                i=(p<8 ? n+1 : n)%32;
                                mic[lane]=inputs[i][offset];
                                host[lane]=playback[i][offset];
                                recording[offset]=capture[lane];
                                output_frame[offset]=dac[lane];
                            end
                            if(fs && n>=8)
                                $fdisplay(fd,"%0d %0d %0128h %0128h",rate,n,recording,output_frame);
                            p=(p+1)%256;bits=bits+1;
                            #1;serial=1;
                        end else serial=0;
                    end
                    @(negedge clk);
                end
                if(n>=8 && (ready!==1 || enabled!==1 || bits!=256 ||
                   dut.mixer.error!==0 || dut.mixer.misses!==0 ||
                   dut.inputs!==12'h0ff || dut.mixer.applied!==(n<12 ? 8'd1 : 8'd2)))begin
                    $display("FAIL rate=%d tick=%d gen=%d",rate,n,dut.mixer.applied);
                    $finish;
                end
            end
        end
        $fclose(fd);
        $display("PASS daw_sends rates=2 ticks=64 frames=48");$finish;
    end
endmodule
