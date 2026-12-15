// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Reopen the controller at a selectable bit offset and ADC FIFO occupancy.
// Evaluate both unfiltered TDM recording pins. No controller-side discard.
module tb_usb_fresh;
    reg clk=0,rst=1,tick=0,wr=0,attached=0;
    reg bclk=0,adc_clk=0,fs=0;
    reg [1:0] adc=0;
    wire [1:0] capture;
    wire enabled;
    reg [31:0] left,right,stim0,stim1;
    integer q,offset,pause_frames,shift,p,step,id,age,at,slot,bitno;
    integer checks,trials,word_id,previous,live,frames,lane;
    integer last_complete;
    reg full,paused;
    reg [31:0] expected,got;
    always #4 clk=~clk;
    betty_system dut(
        .clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
        .attached(attached),.wr(wr),.addr(16'd0),.data(32'h00040fff),
        .usb_enabled(enabled),.adc_clk(adc_clk),.usb_clk(bclk),.adc_fs(fs),
        .usb_fs(fs),.adc_in(adc),.usb_in(2'd0),.usb_out(capture),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.write(1'b0),.last(1'b0),
        .mgmt_byte(8'd0),.consume(1'b0),.network_up(1'b0),.host_session(1'b0));

    task fail;
        input [8*36-1:0] reason;
        begin
            $display("FAIL fresh %s q=%0d phase=%0d hold=%0d shift=%0d age=%0d bit=%0d src=%0d previous=%0d left=%h right=%h depth=%0d",
                reason,q,offset,pause_frames,shift,age,p,id,previous,left,right,
                dut.converters.playback_level);
            $finish;
        end
    endtask

    task observe;
        begin
            left={left[30:0],capture[0]};
            right={right[30:0],capture[1]};
            if(!attached && (enabled!==0 || capture!==0))fail("disabled pin");
            if(p%32==31 && id>=0)begin
                if(slot==0)begin
                    word_id={24'd0,left[23:16]};
                    if(left==0)begin
                        if(previous>=0)fail("gap after release");
                        word_id=-1;
                    end else begin
                        // ADC frames 0..q-1 predate the grant. Frame q began
                        // on the last marker before the grant and may straddle it.
                        if(!attached || word_id<=q || word_id>=id)fail("old or future frame");
                        if(previous>=0 && word_id!=previous+1)fail("reordered capture");
                        previous=word_id;
                    end
                end
                for(lane=0;lane<2;lane=lane+1)begin
                    got=lane==0 ? left : right;
                    expected=0;
                    if(word_id>=0 && slot+8*lane<12)begin
                        expected={8'he1,word_id[7:0],slot[7:0],8'd0}+(lane<<11);
                    end
                    if(got!==expected)fail("capture content or padding");
                    checks=checks+1;
                end
                if(slot==7 && word_id>=0)begin
                    live=live+1;
                    last_complete=word_id;
                end
            end
        end
    endtask

    task run;
        begin
            rst=1;wr=0;tick=0;attached=0;adc_clk=0;bclk=0;fs=0;adc=0;
            repeat(8)@(negedge clk);
            rst=0;wr=1;@(negedge clk);wr=0;
            last_complete=-1;live=0;previous=-1;word_id=-1;
            left=0;right=0;id=-1;p=248;
            at=8+q*256+offset;
            for(step=0;step<at+(q+pause_frames+10)*256;step=step+1)begin
                age=step-at;
                attached=age>=0;
                paused=attached && age<pause_frames*256;
                if(age==0)begin
                    if(id!=q || p!=offset || dut.converters.playback_level!==q[3:0])
                        fail("queue not preloaded");
                end
                fs=p==255;
                slot=p/32; bitno=31-p%32;
                stim0={8'he1,id[7:0],slot[7:0],8'ha5};
                stim1=stim0+32'h800;
                adc={stim1[bitno],stim0[bitno]};
                tick=attached && age%256==shift;
                observe;
                #1;bclk=1;if(!paused)adc_clk=1;
                @(negedge clk);tick=0;
                @(negedge clk);#1;bclk=0;adc_clk=0;
                repeat(3)@(negedge clk);
                if(fs && !paused)id=id+1;
                p=(p+1)%256;
            end
            if(live<4 || enabled!==1)fail("capture failed to resume");
            if(live<frames)frames=live;
            $display("TRIAL %0d %0d %0d %0d %0d %0d %0d",q,offset,shift,
                pause_frames,live,last_complete,checks);
            trials=trials+1;
        end
    endtask

    initial begin
        trials=0;checks=0;frames=100;
        full=$test$plusargs("sweep")!=0;
        for(q=0;q<=8;q=q+1)begin
            for(offset=0;offset<256;offset=offset+1)begin
                if(full || ((q==0 || q==4 || q==8) &&
                   (offset==0 || offset==8 || offset==254 || offset==255)))begin
                    shift=0;pause_frames=0;run;
                end
            end
            if(full || q==0 || q==8)begin
                for(shift=0;shift<=4;shift=shift+1)begin
                    for(pause_frames=0;pause_frames<=4;pause_frames=pause_frames+1)begin
                        offset=128;run;
                    end
                end
            end
            $display("DEPTH q=%0d trials=%0d words=%0d",q,trials,checks);
        end
        if(trials!=(full ? 2529 : 62))fail("test count");
        $display("PASS fresh trials=%0d slots=%0d minimum_run=%0d",
            trials,checks,frames);
        $finish;
    end
endmodule
