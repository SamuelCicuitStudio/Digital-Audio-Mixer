// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
// Check all 98 core input and 76 output bits at their respective edges.
module tb_prototype_bus;
    reg clk=0, adc_clk=0, usb_clk=0;
    always #4 clk=~clk;
    always #10 adc_clk=~adc_clk;
    always #11 usb_clk=~usb_clk;
    reg [97:0] stimulus,prior;
    reg [75:0] expected,next_result;
    wire [75:0] result;
    integer i;
    betty_prototype dut(
        .clk(clk), .adc_clk(adc_clk), .usb_clk(usb_clk),
        .adc_fs(1'b0),.adc_in(2'd0),.usb_fs(1'b0),.usb_in(2'd0),
        .attached(stimulus[97+:1]),
        .rst(stimulus[96+:1]),
        .tick(stimulus[95+:1]),
        .heartbeat(stimulus[94+:1]),
        .mute(stimulus[93+:1]),
        .rx_valid(stimulus[92+:1]),
        .rx_data(stimulus[84+:8]),
        .network_up(stimulus[83+:1]),
        .host_session(stimulus[82+:1]),
        .link_in(stimulus[60+:22]),
        .wr(stimulus[59+:1]),
        .addr(stimulus[43+:16]),
        .data(stimulus[11+:32]),
        .write(stimulus[10+:1]),
        .last(stimulus[9+:1]),
        .mgmt_byte(stimulus[1+:8]),
        .consume(stimulus[0+:1]),
        .usb_enabled(result[75+:1]),
        .audio_ready(result[74+:1]),
        .tx_valid(result[73+:1]),
        .tx_data(result[65+:8]),
        .link_out(result[43+:22]),
        .status(result[11+:32]),
        .writable(result[10+:1]),
        .management(result[9+:1]),
        .mgmt_last(result[8+:1]),
        .mgmt_head(result[0+:8])
    );
    initial begin
        stimulus=0;
        stimulus[96]=1;
        repeat(12) @(negedge clk);
        prior=stimulus;
        for(i=0;i<2500;i=i+1) begin
            stimulus={$random,$random,$random,$random};
            stimulus[96]=0;
            expected=next_result;
            next_result={dut.bus_usb_enabled,dut.bus_audio_ready,dut.bus_tx_valid,dut.bus_tx_data,dut.bus_link_out,dut.bus_status,dut.bus_writable,dut.bus_management,dut.bus_mgmt_last,dut.bus_mgmt_head};
            @(negedge clk);
            if(prior!=={dut.bus_attached,dut.bus_rst,dut.bus_tick,dut.bus_heartbeat,dut.bus_mute,dut.bus_rx_valid,dut.bus_rx_data,dut.bus_network_up,dut.bus_host_session,dut.bus_link_in,dut.bus_wr,dut.bus_addr,dut.bus_data,dut.bus_write,dut.bus_last,dut.bus_mgmt_byte,dut.bus_consume} || (i>0 && result!==expected)) begin
                $display("FAIL prototype_bus index=%0d",i); $finish;
            end
            prior=stimulus;
        end
        $display("PASS prototype_bus cycles=2500");
        $finish;
    end
endmodule
