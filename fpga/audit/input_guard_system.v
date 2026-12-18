// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
// Inject a known converter word at the internal frame boundary to isolate
// the control path. Serial framing is exercised by the system regression.
module tb_guard_system;
    reg clk=0,rst=1,tick=0,wr=0;
    reg [15:0] addr=0;
    reg [31:0] data=0;
    wire [31:0] status;
    always #4 clk=~clk;
    betty_system dut(.clk(clk),.rst(rst),.tick(tick),.mute(1'b0),.heartbeat(1'b1),
        .attached(1'b1),.wr(wr),.addr(addr),.data(data),.status(status),
        .adc_clk(clk),.usb_clk(clk),.adc_fs(1'b0),.usb_fs(1'b0),.adc_in(2'b0),
        .usb_in(2'b0),.link_in(22'b0),.rx_valid(1'b0),.rx_data(8'b0),
        .write(1'b0),.last(1'b0),.mgmt_byte(8'b0),.consume(1'b0),
        .network_up(1'b0),.host_session(1'b0));
    task send;
        input [15:0] address;
        input [31:0] value;
        begin
            wr=1; addr=address; data=value;
            @(negedge clk); wr=0; repeat(2) @(negedge clk);
        end
    endtask
    task frame;
        begin tick=1; @(negedge clk); tick=0; repeat(650) @(negedge clk); end
    endtask
    task verify;
        input ok;
        begin
            if(ok!==1) begin
                $display("FAIL guard_system time=%t status=%h raw=%h",$time,status,dut.raw);
                $finish;
            end
        end
    endtask
    initial begin
        repeat(8) @(negedge clk); rst=0;
        send(0,32'h00040fff);
        force dut.analog={16{24'h123456}};
        force dut.adc_valid=1'b1;
        frame; frame;
        verify(dut.raw=={12{24'h123456}});
        send(16'h0a18,32'h10000000);
        verify(status==0 && dut.input_hold==0);
        send(16'h0a08,32'h10000000);
        verify(status[31:16]==1 && status[0] && !status[2]);
        frame; frame;
        verify(status[2] && dut.local_valid==12'heff);
        verify(dut.raw=={{3{24'h123456}},24'd0,{8{24'h123456}}});
        verify(dut.recording==dut.raw);
        tick=1; @(negedge clk); tick=0; repeat(6) @(negedge clk);
        verify(dut.local_capture==dut.raw);
        repeat(644) @(negedge clk);
        send(16'h0a08,32'h1100011f); verify(status[3] && !status[4]);
        send(16'h0a08,32'h1200013f); verify(status[4]);
        send(16'h0a08,32'h1300013f); frame;
        verify(dut.local_valid==12'hfff);
        send(0,32'h00040eff);
        addr=16'h0a08; repeat(4) @(negedge clk);
        verify(status[5] && !status[3] && status[0]);
        $display("PASS guard_system FLEX09 local USB network role");
        $finish;
    end
endmodule
