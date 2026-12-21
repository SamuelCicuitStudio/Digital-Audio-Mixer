// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Reuse the system vectors, checking one extra frame and both cue slots.
module tb_live_system;
    reg clk=0,rst=1,tick=0,mute=0,heartbeat=1,attached=1,wr=0;
    reg [15:0] addr;
    reg [31:0] data;
    wire [31:0] status;
    reg bclk=0,fs=0;
    reg [1:0] adc,usb;
    wire [1:0] dac,usb_tx;
    reg [21:0] links=0;
    wire [21:0] forwarded;
    reg rv=0,write=0,last=0,consume=0;
    reg [7:0] din,mgmt;
    wire tv,available,waiting,ending,complete,enabled;
    wire [7:0] dout,read_data;
    reg [31:0] cfg[0:758];
    reg [335:0] expected[0:19];
    reg [7:0] ethernet[0:21959],arp[0:71];
    integer rate,n,t,i,j,bit_index,frac,period,completed,worst,tx_count,tag,slot;
    integer packet_bytes,frames;
    reg [23:0] word_value;
    reg want;
    always #4 clk=~clk;
    betty_system dut(clk,rst,tick,mute,heartbeat,attached,wr,addr,data,status,
        bclk,fs,bclk,fs,adc,usb,dac,usb_tx,links,forwarded,rv,din,tv,dout,write,
        last,mgmt,available,consume,waiting,ending,read_data,complete,enabled,1'b1,1'b1,rst);

    task fail;
        begin
            $display("FAIL system rate=%0d frame=%0d t=%0d complete=%b phase=%d mask=%h strips=%h link=%h lost=%d bad=%d sent=%d",
                     rate,n,t,complete,dut.mixer.phase,dut.local_valid,dut.mixer.live,dut.active,dut.lost,dut.bad,tx_count);
            $display("dac=%h expected=%h bit_index=%d slot=%d want=%b data=%b",dut.outputs,expected[n],bit_index,slot,want,dac);
            $display("mixed=%h usb_rx=%h",dut.mixed,dut.usb[47:0]);
            $display("tag=%0d usb=%b cue=%h power=%h capture=%b",tag,usb_tx,dut.cue,dut.power_status,dut.capture_ready);
            $finish;
        end
    endtask
    task control;
        input [15:0] address;
        input [31:0] word_in;
        begin
            wr=1; addr=address; data=word_in;
            @(negedge clk); wr=0;
        end
    endtask
    task drives;
        integer lane;
        begin
            fs=bit_index==255;
            for(lane=0;lane<2;lane=lane+1) begin
                slot=lane*8+bit_index/32;
                word_value=(slot+1)*65536;
                adc[lane]=bit_index%32<24 ? word_value[23-bit_index%32] : 0;
                usb[lane]=bit_index%32<24 ? ~word_value[23-bit_index%32] : 0;
                if(tag>=0 && tag<20) begin
                    word_value=0;
                    if(tag>=1 && slot<14) word_value=expected[tag-1][24*slot+:24];
                    if(tag>=2 && slot>=14)
                        word_value=$signed(expected[tag-1][24*(slot-2)+:24])>>>5;
                    want=bit_index%32<24 ? word_value[23-bit_index%32] : 0;
                    if(dac[lane]!==want) fail;
                    // No converter words were queued at attach. Discard the frame in flight.
                    word_value=tag>=1 && slot<6 ? (slot+1)*65536 : 0;
                    want=bit_index%32<24 ? word_value[23-bit_index%32] : 0;
                    if(usb_tx[lane]!==want) fail;
                end
            end
        end
    endtask
    task prime;
        begin
            tag=-1; fs=0; adc=0; usb=0;
            repeat(8) begin #12; bclk=1; #12; bclk=0; end
            fs=1; #12; bclk=1; #12; bclk=0;
            // Leave eight bit times between the next marker and each core tick.
            for(i=0;i<264;i=i+1) begin
                // Keep the next launch outside the sampling edge delta cycle.
                #1; bit_index=i%256; drives;
                #11; bclk=1; #12; bclk=0;
            end
            bit_index=8;
            @(negedge clk);
        end
    endtask
    initial begin
        $readmemh("system.cfg",cfg);
        $readmemh("system.dac",expected);
        $readmemh("system.net",ethernet);
        $readmemh("system.arp",arp);
        worst=0; frames=0;
        for(rate=0;rate<3;rate=rate+1) begin
            rst=1; tick=0; wr=0; rv=0; write=0; last=0; fs=0; bclk=0;
            repeat(5) @(negedge clk); rst=0;
            control(16'h0c00,32'hb7d00023);
            control(16'h0d00,32'h04000030);
            control(0,(rate<<18)+63);
            for(i=0;i<585;i=i+1) control(1024+i,cfg[i]);
            control(2048,0);
            control(2304,0);
            for(i=0;i<86;i=i+1) control(2305,cfg[585+i]);
            control(2306,cfg[671]);
            prime;
            frac=0; tx_count=0;
            period=125000000/(48000<<rate);
            for(n=0;n<20;n=n+1) begin
                completed=0;
                for(t=0;t<period;t=t+1) begin
                    tick=t==0;
                    rv=t<366;
                    if(rv) din=ethernet[(rate*20+n)*366+t];
                    write=t<60; last=t==59;
                    if(write) begin
                        mgmt=arp[t+8];
                        if(!available) fail;
                    end
                    // Write the next scene while the current DSP and MACs run.
                    wr=n==1 && t<90;
                    if(wr) begin
                        if(t==0) begin addr=2; data=2; end
                        if(t==1) begin addr=3; data=2; end
                        if(t==2) begin addr=2304; data=0; end
                        if(t>=3 && t<=88) begin addr=2305; data=cfg[672+t-3]; end
                        if(t==89) begin addr=2306; data=cfg[758]; end
                    end
                    frac=frac+512;
                    if(frac>=period) begin
                        frac=frac-period; #1;
                        if(!bclk) begin
                            tag=bit_index>=8 ? n-2 : n-1;
                            drives; #1; bclk=1;
                            bit_index=(bit_index+1)%256;
                        end else bclk=0;
                    end
                    @(negedge clk);
                    if(tv) tx_count=tx_count+1;
                    if(t==2 && (dut.local_valid!==63 || !dut.have_usb ||
                       dut.have_net!==(n!=0))) fail;
                    if(t==227 && dut.mixer.live!==4095) fail;
                    if(complete && completed==0) begin
                        completed=t+1;
                        if(completed>worst) worst=completed;
                    end
                    if(dut.mixer.error || dut.mixer.misses!=0) fail;
                end
                if(n>0 && (dut.outputs!==expected[n-1] || dut.live_ready!==1)) fail;
                // One core edge after fabric completion for the registered
                // quantizer. The following tick still publishes the same samples.
                if(dut.mixed!==expected[n] || !complete || completed==0 ||
                   completed!=(n>=2 && n<17 ? 617 : 433)) fail;
                if(tx_count!=(n+1)*438 || dut.bad || dut.rejected || dut.overruns || dut.lost!=1) fail;
                frames=frames+1;
            end
            $display("SYSTEM rate=%0d slots=%0d peak=%0d margin=%0d",48000<<rate,period,worst,period-worst);
            // Explicit supervisor mute and a missing peer do not reset the core.
            mute=1; attached=0; @(negedge clk);
            if(dut.dac_word!==0 || enabled || !complete) fail;
            attached=1; mute=0;
        end
        $display("PASS live_system frames=%0d mono=12 bands=8 usb_to_network=1 sources=180 peak=%0d outputs=14 cue_slots=2",frames,worst);
        $finish;
    end
endmodule
