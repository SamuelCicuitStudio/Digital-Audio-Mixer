// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// V18 digital portion only. Simulate one powered device with no analog I/O.
// An independent controller must isolate a real connector before changing it.
module tb_roles;
    reg clk=0,rst=1,tick=0,wr=0,serial=0,fs=0;
    reg [1:0] adc=0,usb=0;
    reg [15:0] addr;
    reg [31:0] data,digest,job;
    wire [31:0] status;
    wire [1:0] dac,usb_tx;
    wire ready,enabled;
    integer i,n,phase,bit_time,divisor,slot,changes,checks;
    reg [11:0] expected,next,old;
    reg [23:0] expected_adc,expected_dac;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(tick),.mute(1'b0),
        .heartbeat(1'b1),.attached(1'b1),.wr(wr),.addr(addr),.data(data),.status(status),
        .adc_clk(serial),.usb_clk(serial),.adc_fs(fs),.usb_fs(fs),
        .adc_in(adc),.usb_in(usb),.dac_out(dac),.usb_out(usb_tx),.link_in(22'd0),
        .rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),.mgmt_byte(8'd0),
        .consume(1'b0),.audio_ready(ready),.usb_enabled(enabled),
        .network_up(1'b0),.host_session(1'b0));
    task put;
        input [15:0] a;
        input [31:0] d;
        begin wr=1; addr=a; data=d; @(negedge clk); wr=0; end
    endtask
    task fail;
        begin
            $display("FAIL roles frame=%0d phase=%0d slot=%0d mask=%h want=%h adc=%h dac=%h main=%h",
                n,phase,slot,dut.inputs,expected,dut.raw[slot*24+:24],
                dut.outputs[slot*24+:24],dut.outputs[335:288]);
            $finish;
        end
    endtask
    task check;
        input [11:0] direction;
        input [11:0] ramp;
        input integer gain;
        begin
            expected=direction;
            if(dut.inputs!==direction || dut.level!==gain || !ready || !enabled ||
                dut.rate!==1 || dut.join_group!==0 || dut.mixer.error ||
                dut.dac_word[335:288]!==48'h100000100000) fail;
            for(slot=0;slot<12;slot=slot+1) begin
                expected_adc=direction[slot] ? (ramp[slot] ? gain*65536 : 24'h200000) : 0;
                expected_dac=direction[slot] ? 0 : (ramp[slot] ? gain*32768 : 24'h100000);
                if(dut.raw[slot*24+:24]!==expected_adc ||
                    dut.dac_word[slot*24+:24]!==expected_dac ||
                    (dut.local_valid[slot] && dut.dac_word[slot*24+:24]!=0)) fail;
                checks=checks+1;
            end
        end
    endtask
    integer pos;
    reg [23:0] token;
    initial begin
        repeat(4) @(negedge clk); rst=0;
        expected=12'h03f; checks=0; changes=0;
        if(dut.inputs!==expected) fail;
        // Known USB playback is present on all fourteen routes. Only the
        // direction bit can inhibit an assigned output. Main always passes.
        put(2304,0); digest=32'h42545901;
        for(i=0;i<14;i=i+1) begin
            job=32'h04008000 | (24<<18);
            put(2305,job);
            digest={digest[26:0],digest[31:27]}^job;
        end
        put(2306,digest);
        bit_time=8; divisor=0;
        for(n=0;n<151;n=n+1) begin
            pos=(n-5)%73;
            old=n<78 ? 12'h03f : 12'h13f;
            next=n<78 ? 12'h13f : 12'h13d;
            for(phase=0;phase<1302;phase=phase+1) begin
                tick=phase==0;
                wr=0;
                if(n>=5 && phase==1200) begin
                    case(pos)
                        0: begin wr=1; addr=0; data=32'h40000|next; end
                        1: token=dut.transaction[23:0];
                        33: begin wr=1; addr=12; data={8'ha2,token}; end
                        34: begin wr=1; addr=12; data={8'h51,token}; end
                        35: begin wr=1; addr=12; data={8'ha2,token}; end
                    endcase
                end
                divisor=divisor+512;
                if(divisor>=1302) begin
                    divisor=divisor-1302; #1;
                    if(!serial) begin
                        fs=bit_time==255;
                        adc=bit_time%32==2 ? 3 : 0;
                        usb=bit_time%32==3 ? 3 : 0;
                        bit_time=(bit_time+1)%256;
                        #1; serial=1;
                    end else serial=0;
                end
                @(negedge clk);
                if(n>=5 && phase==1250) begin
                    if(pos<32) check(old,old^next,32-pos);
                    else if(pos<36) check(old,old^next,0);
                    else if(pos<68) check(next,old^next,pos-36);
                    else check(next,0,32);
                    if(pos==36) changes=changes+1;
                end
            end
        end
        addr=16'h0330; repeat(2) @(negedge clk); if(status!==32'h100000) fail;
        addr=16'h0119; repeat(2) @(negedge clk); if(status!==1) fail;
        addr=16'h0118; repeat(2) @(negedge clk); if(status!==0) fail;
        if(changes!=2 || checks!=1752 || dut.profile[31:24]!==2) fail;
        for(i=0;i<10;i=i+1) begin
            addr=16+i;
            repeat(2) @(negedge clk);
            if(^status===1'bx) fail;
            if(i<5 && status!==dut.adc_counts[32*i+:32]) fail;
            if(i>=5 && status!==dut.usb_counts[32*(i-5)+:32]) fail;
            // Both inputs were empty on their first warm-up tick.
            if((i==0 || i==5) && status==0) fail;
        end
        $display("PASS roles counters=10 fs=96000 changes=2 slot_checks=1752 ramp=32 main_stable=1 reset_during_run=0");
        $finish;
    end
endmodule
