// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_storage;
    reg clk=0,rst=1,wr=0,mute=0;
    reg [31:0] data=0;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(1'b0),.mute(mute),
        .heartbeat(1'b0),.attached(1'b1),.wr(wr),.addr(16'h0c00),.data(data),
        .adc_clk(clk),.adc_fs(1'b0),.usb_clk(clk),.usb_fs(1'b0),
        .adc_in(2'b0),.usb_in(2'b0),.link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),
        .write(1'b0),.last(1'b0),.mgmt_byte(8'd0),.consume(1'b0),
        .network_up(1'b1),.host_session(1'b1));
    task role;
        input [31:0] value;
        begin data=value; wr=1; @(negedge clk); wr=0; end
    endtask
    task test;
        input ok;
        begin if (ok!==1'b1) begin $display("FAIL storage %h",data); $finish; end end
    endtask
    initial begin
        repeat(4) @(negedge clk);
        rst=0;
        force dut.join_asked=0;
        force dut.mix_ready=1;
        force dut.capture_ready=1;
        force dut.outputs={48'habcdef123456,{288{1'b1}}};
        force dut.usb={{336{1'b1}},48'h987654012345};
        force dut.raw={288{1'b1}};
        role(32'hb7d0010b);
        test(dut.usb_attached && dut.storage && !dut.usb_audio);
        test(dut.recording=={240'd0,48'habcdef123456});
        test(dut.returns=={240'd0,48'h987654012345});
        mute=1; @(negedge clk); test(dut.recording==0);
        mute=0; role(0); test(!dut.usb_attached && !dut.audio_ready && !dut.tx_valid);
        role(32'hb7d00025); test(dut.usb_attached && !dut.storage && dut.recording=={288{1'b1}});
        force dut.join_asked=1;
        @(negedge clk); test(!dut.audio_ready && !dut.usb_attached && dut.link_out==0);
        role(32'hb7d00033); test(dut.audio_ready && dut.join_group);
        role(32'hb7d00015); test(!dut.join_group && !dut.audio_ready);
        $display("PASS Main LR to drive, stereo file return, normal 12-channel capture, rack isolation");
        $finish;
    end
endmodule
