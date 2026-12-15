// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Inject an illegal direction state while recording and playing. Distinguish
// immediate inhibition of new data from the drain of an existing TDM frame.
module tb_flex_fault_path;
    reg clk=0,rst=1,tick=0,wr=0,bclk=0,fs=0;
    reg [15:0] addr=0;
    reg [31:0] data=0,job,digest;
    wire [31:0] status;
    reg [1:0] mic=0,player=0;
    wire [1:0] dac,capture;
    reg expected_dac,expected_pcm;
    integer i,n,p,t,acc,frame,lane,slot,old_bits,checked;
    always #4 clk=~clk;
    betty_system dut(
        .clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
        .attached(1'b1),.wr(wr),.addr(addr),.data(data),.status(status),
        .adc_clk(bclk),.usb_clk(bclk),.adc_fs(fs),.usb_fs(fs),
        .adc_in(mic),.usb_in(player),.dac_out(dac),.usb_out(capture),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),
        .mgmt_byte(8'd0),.consume(1'b0),.network_up(1'b0),.host_session(1'b0));
    task put;
        input [15:0] a;
        input [31:0] value;
        begin wr=1;addr=a;data=value;@(negedge clk);wr=0;end
    endtask
    task fail;
        begin
            $display("FAIL flex_fault_path tick=%0d cycle=%0d p=%0d dac=%b pcm=%b status=%h",n,t,p,dac,capture,status);
            $finish;
        end
    endtask
    initial begin
        repeat(6)@(negedge clk);rst=0;
        put(2304,0);digest=32'h42545901;
        for(i=0;i<14;i=i+1)begin
            job=32'h04008000|(24<<18);put(2305,job);
            digest={digest[26:0],digest[31:27]}^job;
        end
        put(2306,digest);
        p=8;acc=0;checked=0;old_bits=0;
        for(n=0;n<13;n=n+1)begin
            for(t=0;t<1302;t=t+1)begin
                tick=t==0;
                if(n==9 && tick)begin
                    if(dut.dac_word[335:288]!==48'h100000100000 ||
                       dut.local_valid!==12'h03f || dut.recording[23:0]!==24'h200000)fail;
                    dut.flex.state=7;addr=12;#1;
                    if(dut.dac_word!==0 || dut.recording!==0 || dut.local_valid!==0)fail;
                end
                acc=acc+512;
                if(acc>=1302)begin
                    acc=acc-1302;#1;
                    if(!bclk)begin
                        fs=p==255;
                        mic=p%32==2 ? 3 : 0;
                        player=p%32==3 ? 3 : 0;
                        frame=n+(p<8 ? 1 : 0);
                        if(frame>=6 && frame<=12)for(lane=0;lane<2;lane=lane+1)begin
                            slot=lane*8+p/32;
                            expected_dac=frame<=9 && slot>=6 && slot<14 && p%32==3;
                            expected_pcm=frame<=9 && slot<6 && p%32==2;
                            if(dac[lane]!==expected_dac || capture[lane]!==expected_pcm)fail;
                            if(n==9 && (dac[lane] || capture[lane]))old_bits=old_bits+1;
                            checked=checked+2;
                        end
                        p=(p+1)%256;#1;bclk=1;
                    end else bclk=0;
                end
                @(negedge clk);
                if(n>=9 && (dut.changed!==4095 || dut.level!==0 || dut.inputs!==63 ||
                    dut.dac_word!==0 || dut.recording!==0 || dut.local_valid!==0 ||
                    dut.transaction[26:24]!==7 || dut.mixer.error!==0))fail;
            end
        end
        // Frame 9 had sent both slot-0 bits on lane 0 (mic) and lane 1 (DAC)
        // before injection. Twelve of the fourteen set bits remain.
        if(status[26:24]!==7 || checked!=7168 || old_bits!=12)fail;
        rst=1;repeat(2)@(negedge clk);
        if(dut.transaction[26:24]!==0 || dut.level!==32 || dut.inputs!==63)fail;
        $display("PASS flex_fault_path tick=9 first_silent_frame=10 checked_bits=%0d old_set_bits=%0d",checked,old_bits);
        $finish;
    end
endmodule
