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
    reg [11:0] expected,next,old,up,down;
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
        begin
            if(dut.inputs!==expected || dut.local_valid!==expected || !ready ||
                !enabled || dut.rate!==1 || dut.join_group!==0 || dut.mixer.error ||
                dut.dac_word[335:288]!==48'h100000100000) fail;
            for(slot=0;slot<12;slot=slot+1) begin
                expected_adc=expected[slot] ? 24'h200000 : 0;
                expected_dac=expected[slot] ? 0 : 24'h100000;
                if(dut.raw[slot*24+:24]!==expected_adc ||
                    dut.dac_word[slot*24+:24]!==expected_dac) fail;
                checks=checks+1;
            end
        end
    endtask
    initial begin
        repeat(4) @(negedge clk); rst=0;
        expected=12'h03f; up=0; down=0; checks=0; changes=0;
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
        for(n=0;n<33;n=n+1) begin
            next=expected;
            if(n==5) next=12'h13f;       // 09 becomes input
            if(n==6) next=12'h13d;       // 02 becomes output
            if(n>=7 && n<19) next=expected ^ (1<<(n-7));
            if(n>=19 && n<31) next=expected ^ (1<<(30-n));
            for(phase=0;phase<1302;phase=phase+1) begin
                tick=phase==0;
                // Commit a single-bit change after publication. Check the
                // direct mask one clock later and again on the next frame.
                wr=phase==1200 && next!=expected;
                if(wr) begin
                    check;
                    old=expected;
                    addr=0; data=32'h40000 | next;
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
                if(wr) begin
                    up=up|(next & ~old);
                    down=down|(old & ~next);
                    expected=next;
                    changes=changes+1;
                    check;
                end
                if(n>=5 && phase==1250) check;
            end
        end
        if(changes!=26 || up!==12'hfff || down!==12'hfff || expected!==12'h13d ||
            checks!=960) fail;
        $display("PASS roles fs=96000 changes=26 slot_checks=960 both_directions=12 main_stable=1 reset_during_run=0");
        $finish;
    end
endmodule
