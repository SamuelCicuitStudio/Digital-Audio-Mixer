// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Drive the mixer's completed sample register. Existing tb_system tests
// the same integration with real source loading and serial conversion.
module tb_aux_phones;
    reg clk=0,rst=1,tick=0,mute=0,wr=0;
    reg [15:0] addr=0;
    reg [31:0] data=0;
    reg [335:0] pcm;
    wire [31:0] status;
    integer i,j,expected,coefficient;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(tick),.mute(mute),
        .heartbeat(1'b0),.attached(1'b0),.wr(wr),.addr(addr),.data(data),.status(status),
        .adc_clk(clk),.adc_fs(1'b0),.usb_clk(clk),.usb_fs(1'b0),
        .adc_in(2'b0),.usb_in(2'b0),.link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),
        .write(1'b0),.last(1'b0),.mgmt_byte(8'd0),.consume(1'b0),
        .network_up(1'b0),.host_session(1'b0));
    task put;
        input [15:0] a;
        input [31:0] d;
        begin
            addr=a; data=d; wr=1; @(negedge clk); wr=0;
        end
    endtask
    task frame;
        begin
            tick=1; @(negedge clk); tick=0; @(negedge clk);
            if(!mute && dut.dac_word[383:288]!=={48'd0,pcm[335:288]}) begin
                $display("FAIL Main or reserved slots"); $finish;
            end
        end
    endtask
    task expect_slot;
        input integer channel;
        input [23:0] value;
        begin
            if(dut.dac_word[24*channel+:24]!==value) begin
                $display("FAIL slot %d got %h want %h",channel,dut.dac_word[24*channel+:24],value);
                $finish;
            end
        end
    endtask
    initial begin
        pcm[335:288]=48'h123456fedcba;
        for(i=0;i<12;i=i+1) pcm[i*24+:24]=i%2 ? -65536 : 65536;
        force dut.outputs=pcm;
        force dut.audio_ready=1;
        repeat(6) @(negedge clk);
        rst=0; put(0,0); frame;
        for(i=0;i<12;i=i+1) expect_slot(i,pcm[24*i+:24]);
        // Enter headphones without permission. No direct activation.
        for(i=0;i<12;i=i+1) put('h0b00+i,32'h20000+(i+1)*4096);
        frame; put('h0b10,4095); frame;
        if(dut.dac_word[287:0]!==0) begin $display("FAIL transition"); $finish; end
        for(i=0;i<12;i=i+1) put('h0b00+i,32'h20000+(i+1)*4096);
        frame;
        for(j=1;j<=48;j=j+1) begin
            frame;
            for(i=0;i<12;i=i+1) begin
                coefficient=(i+1)*4096;
                expected=j*1024<coefficient ? j*1024 : coefficient;
                expect_slot(i,i%2 ? -expected : expected);
            end
        end
        addr='h0b0b; repeat(2) @(negedge clk);
        if(status!==32'hac000) begin $display("FAIL status %h",status); $finish; end
        // Independent trim and sign, including the console's -18 dB case.
        put('h0b00,32'h20000+8250); repeat(6) frame;
        expect_slot(0,8250); expect_slot(1,-8192);
        put('h0b0b,32'h30000); repeat(17) frame;
        pcm[287:264]=24'h800000; @(negedge clk); expect_slot(11,-4194304);
        pcm[287:264]=24'h7fffff; @(negedge clk); expect_slot(11,4194304);
        put('h0b01,32'h60000); frame; expect_slot(1,0);
        put('h0b00,32'h30001); frame; expect_slot(0,0);
        put('h0b10,4095-4); frame; expect_slot(2,0); expect_slot(3,-16384);
        // A stale unmute must not survive a grant arriving before commit.
        put('h0b02,32'h21000); put('h0b10,4095); repeat(8) frame; expect_slot(2,0);
        put('h0b02,32'h21000); repeat(5) frame; expect_slot(2,4096);
        // Changing back to line requires a second command.
        put('h0b03,0); frame; expect_slot(3,0);
        put('h0b03,0); frame; expect_slot(3,-65536);
        repeat(130) frame; expect_slot(2,0); expect_slot(3,-65536);
        put('h0b10,4095); frame; expect_slot(2,0);
        put('h0b02,32'h21000); repeat(5) frame; expect_slot(2,4096);
        force dut.input_hold=12'h004; frame; expect_slot(2,0);
        release dut.input_hold;
        put('h0b10,4095); put('h0b02,32'h21000); repeat(5) frame;
        force dut.changed=12'h004; frame; expect_slot(2,0);
        release dut.changed;
        force dut.inputs=12'h008; frame; expect_slot(3,0);
        release dut.inputs;
        mute=1; frame;
        if(dut.dac_word!==0) begin $display("FAIL global mute"); $finish; end
        mute=0; frame; expect_slot(2,0);
        put('h0b10,4095); put('h0b02,32'h21000); repeat(5) frame; expect_slot(2,4096);
        repeat(4098) @(negedge clk); frame; expect_slot(2,0);
        rst=1; repeat(3) @(negedge clk);
        if(dut.flex_playback!==0) begin $display("FAIL reset"); $finish; end
        $display("PASS aux_phones lanes=12 ramp_checks=576 Main=unchanged expiry=muted");
        $finish;
    end
endmodule
