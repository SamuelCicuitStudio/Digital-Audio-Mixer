// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Exercise two parallel datapaths. A request uses the pre-update ramp value.
// The raw MAC always receives the ramped coefficient, even during gain bypass.
module betty_dsp_probe (
    input wire clk, rst, valid, first, bypass,
    input wire signed [23:0] sample,
    input wire signed [17:0] target,
    input wire [17:0] step,
    output wire signed [17:0] gain,
    output wire out_valid,
    output wire signed [23:0] result,
    output wire clipped,
    output wire signed [47:0] total,
    output wire mac_clipped
);
    gain_ramp ramp(clk,rst,valid,target,step,gain);
    sample_gain scale(clk,rst,valid,bypass,sample,gain,out_valid,result,clipped);
    mix_mac mix(clk,rst,valid,first,sample,gain,total,mac_clipped);
endmodule
