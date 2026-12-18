// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Parallel evaluation interface only. Core inputs have a pad register and
// a distribution register. Outputs have a staging register and pad register. Both serial
// interfaces retain their own clocks. Hold rst high and source strobes low
// during startup until the two input stages and internal reset have settled.
module betty_prototype(
    input wire adc_clk,
    input wire adc_fs,
    input wire [1:0] adc_in,
    output wire [1:0] dac_out,
    input wire usb_clk,
    input wire usb_fs,
    input wire [1:0] usb_in,
    output wire [1:0] usb_out,
    input wire attached,
    output reg usb_enabled,
    input wire clk,
    input wire rst,
    input wire tick,
    input wire heartbeat,
    input wire mute,
    output reg audio_ready,
    input wire rx_valid,
    input wire [7:0] rx_data,
    output reg tx_valid,
    output reg [7:0] tx_data,
    input wire network_up,
    input wire host_session,
    input wire [21:0] link_in,
    output reg [21:0] link_out,
    input wire wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    output reg [31:0] status,
    input wire write,
    input wire last,
    input wire [7:0] mgmt_byte,
    output reg writable,
    input wire consume,
    output reg management,
    output reg mgmt_last,
    output reg [7:0] mgmt_head
);
    (* IOB = "TRUE" *) reg pad_attached;
    reg bus_attached;
    (* IOB = "TRUE" *) reg pad_rst;
    reg bus_rst;
    (* IOB = "TRUE" *) reg pad_tick;
    reg bus_tick;
    (* IOB = "TRUE" *) reg pad_heartbeat;
    reg bus_heartbeat;
    (* IOB = "TRUE" *) reg pad_mute;
    reg bus_mute;
    (* IOB = "TRUE" *) reg pad_rx_valid;
    reg bus_rx_valid;
    (* IOB = "TRUE" *) reg [7:0] pad_rx_data;
    reg [7:0] bus_rx_data;
    (* IOB = "TRUE" *) reg pad_network_up;
    reg bus_network_up;
    (* IOB = "TRUE" *) reg pad_host_session;
    reg bus_host_session;
    (* IOB = "TRUE" *) reg [21:0] pad_link_in;
    reg [21:0] bus_link_in;
    (* IOB = "TRUE" *) reg pad_wr;
    reg bus_wr;
    (* IOB = "TRUE" *) reg [15:0] pad_addr;
    reg [15:0] bus_addr;
    (* IOB = "TRUE" *) reg [31:0] pad_data;
    reg [31:0] bus_data;
    (* IOB = "TRUE" *) reg pad_write;
    reg bus_write;
    (* IOB = "TRUE" *) reg pad_last;
    reg bus_last;
    (* IOB = "TRUE" *) reg [7:0] pad_mgmt_byte;
    reg [7:0] bus_mgmt_byte;
    (* IOB = "TRUE" *) reg pad_consume;
    reg bus_consume;
    wire bus_usb_enabled;
    wire bus_audio_ready;
    wire bus_tx_valid;
    wire [7:0] bus_tx_data;
    wire [21:0] bus_link_out;
    wire [31:0] bus_status;
    wire bus_writable;
    wire bus_management;
    wire bus_mgmt_last;
    wire [7:0] bus_mgmt_head;
    (* SHREG_EXTRACT = "NO" *) reg stage_usb_enabled;
    (* SHREG_EXTRACT = "NO" *) reg stage_audio_ready;
    (* SHREG_EXTRACT = "NO" *) reg stage_tx_valid;
    (* SHREG_EXTRACT = "NO" *) reg [7:0] stage_tx_data;
    (* SHREG_EXTRACT = "NO" *) reg [21:0] stage_link_out;
    (* SHREG_EXTRACT = "NO" *) reg [31:0] stage_status;
    (* SHREG_EXTRACT = "NO" *) reg stage_writable;
    (* SHREG_EXTRACT = "NO" *) reg stage_management;
    (* SHREG_EXTRACT = "NO" *) reg stage_mgmt_last;
    (* SHREG_EXTRACT = "NO" *) reg [7:0] stage_mgmt_head;
    always @(posedge clk) begin
        pad_attached<=attached; bus_attached<=pad_attached;
        pad_rst<=rst; bus_rst<=pad_rst;
        pad_tick<=tick; bus_tick<=pad_tick;
        pad_heartbeat<=heartbeat; bus_heartbeat<=pad_heartbeat;
        pad_mute<=mute; bus_mute<=pad_mute;
        pad_rx_valid<=rx_valid; bus_rx_valid<=pad_rx_valid;
        pad_rx_data<=rx_data; bus_rx_data<=pad_rx_data;
        pad_network_up<=network_up; bus_network_up<=pad_network_up;
        pad_host_session<=host_session; bus_host_session<=pad_host_session;
        pad_link_in<=link_in; bus_link_in<=pad_link_in;
        pad_wr<=wr; bus_wr<=pad_wr;
        pad_addr<=addr; bus_addr<=pad_addr;
        pad_data<=data; bus_data<=pad_data;
        pad_write<=write; bus_write<=pad_write;
        pad_last<=last; bus_last<=pad_last;
        pad_mgmt_byte<=mgmt_byte; bus_mgmt_byte<=pad_mgmt_byte;
        pad_consume<=consume; bus_consume<=pad_consume;
        stage_usb_enabled<=bus_usb_enabled; usb_enabled<=stage_usb_enabled;
        stage_audio_ready<=bus_audio_ready; audio_ready<=stage_audio_ready;
        stage_tx_valid<=bus_tx_valid; tx_valid<=stage_tx_valid;
        stage_tx_data<=bus_tx_data; tx_data<=stage_tx_data;
        stage_link_out<=bus_link_out; link_out<=stage_link_out;
        stage_status<=bus_status; status<=stage_status;
        stage_writable<=bus_writable; writable<=stage_writable;
        stage_management<=bus_management; management<=stage_management;
        stage_mgmt_last<=bus_mgmt_last; mgmt_last<=stage_mgmt_last;
        stage_mgmt_head<=bus_mgmt_head; mgmt_head<=stage_mgmt_head;
    end
    betty_system engine(
        .adc_clk(adc_clk),
        .adc_fs(adc_fs),
        .adc_in(adc_in),
        .dac_out(dac_out),
        .usb_clk(usb_clk),
        .usb_fs(usb_fs),
        .usb_in(usb_in),
        .usb_out(usb_out),
        .attached(bus_attached),
        .usb_enabled(bus_usb_enabled),
        .clk(clk),
        .rst(bus_rst),
        .tick(bus_tick),
        .heartbeat(bus_heartbeat),
        .mute(bus_mute),
        .audio_ready(bus_audio_ready),
        .rx_valid(bus_rx_valid),
        .rx_data(bus_rx_data),
        .tx_valid(bus_tx_valid),
        .tx_data(bus_tx_data),
        .network_up(bus_network_up),
        .host_session(bus_host_session),
        .link_in(bus_link_in),
        .link_out(bus_link_out),
        .wr(bus_wr),
        .addr(bus_addr),
        .data(bus_data),
        .status(bus_status),
        .write(bus_write),
        .last(bus_last),
        .mgmt_byte(bus_mgmt_byte),
        .writable(bus_writable),
        .consume(bus_consume),
        .management(bus_management),
        .mgmt_last(bus_mgmt_last),
        .mgmt_head(bus_mgmt_head)
    );
endmodule
