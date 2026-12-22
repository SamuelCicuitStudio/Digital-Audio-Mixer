// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Inject known samples at the two transport boundaries. Exercise the
// real lease, grant, bridge resets and return mux independently of codecs.
module tb_dual_port;
    reg clk=0,rst=1,wr=0,mute=0,attached=1,host_stream=1;
    reg [31:0] data=0;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(1'b0),.mute(mute),
        .heartbeat(1'b0),.attached(attached),.wr(wr),.addr(16'h0c00),.data(data),
        .adc_clk(clk),.adc_fs(1'b0),.usb_clk(clk),.usb_fs(1'b0),
        .adc_in(2'b0),.usb_in(2'b0),.link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),
        .write(1'b0),.last(1'b0),.mgmt_byte(8'd0),.consume(1'b0),
        .network_up(1'b1),.host_session(1'b1),.host_stream(host_stream),
        .fx_clk(clk),.fx_online(1'b1),.fx_read(1'b0),.fx_strobe(1'b0));

    task role;
        input [31:0] value;
        begin data=value; wr=1; @(negedge clk); wr=0; repeat(10) @(negedge clk); end
    endtask
    task check;
        input ok;
        begin if(ok!==1'b1) $fatal(1,"Dual port failure at %t lease %h",$time,data); end
    endtask
    initial begin
        repeat(4) @(negedge clk);
        rst=0;
        force dut.join_asked=0;
        force dut.mix_ready=1;
        force dut.capture_ready=1;
        force dut.outputs={48'habcdef123456,288'd0};
        force dut.usb={{336{1'b1}},48'h987654012345};
        force dut.usb_valid=1;
        force dut.raw={12{24'h111111}};
        force dut.fx_return={12{24'h222222}};
        force dut.fx_valid=1;
        role(32'hb7d0012b);
        check(dut.fx_enabled && dut.sai_enabled);
        check(dut.recording=={240'd0,48'habcdef123456} && dut.fx_capture=={12{24'h111111}});
        check(dut.fx_main==48'habcdef123456);
        check(dut.returns=={12{24'h222222}} && dut.local_return_valid);
        force dut.fx_valid=0;
        @(negedge clk);
        check(!dut.local_return_valid && !dut.host_return);
        role(32'hb7d00023);
        check(dut.fx_enabled && !dut.sai_enabled && dut.recording==0);
        check(dut.fx_main==48'habcdef123456);
        attached=0;
        role(32'hb7d0010b);
        check(!dut.fx_enabled && dut.host_return);
        check(dut.returns=={240'd0,48'h987654012345});
        host_stream=0;
        role(32'hb7d0010b);
        check(!dut.sai_enabled && !dut.fx_enabled);
        host_stream=1;
        role(32'hb7d0008b);
        check(!dut.sai_enabled && !dut.fx_enabled && !dut.local_return_on);
        attached=1;
        role(32'hb7d00025);
        check(dut.fx_enabled && !dut.sai_enabled);
        mute=1;
        role(32'hb7d0012b);
        check(!dut.fx_enabled && !dut.sai_enabled);
        $display("PASS independent HOST stereo, FX3 capture, underrun, removal and mute");
        $finish;
    end
endmodule
