// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One independent test lane. Transaction interface only, no product pins.
// Program FIR words 0..7 then biquad words 8..12 while idle. Reset loads unity.
// The parallel MAC exposes a selectable quarter of its raw 64-bit sum.
module betty_foundations (
    input wire clk, rst, valid, first,
    input wire [2:0] bypass,
    output wire ready,
    input wire signed [23:0] sample,
    input wire signed [17:0] target,
    input wire [17:0] step,
    input wire write_coeff,
    input wire [3:0] address,
    input wire [31:0] coeff,
    input wire [1:0] word_select,
    output wire [15:0] sum_word,
    output reg out_valid, clipped,
    output reg signed [23:0] result,
    output wire snapshot,
    output wire [15:0] last_tag,
    output wire [23:0] peak, rms
);
    localparam [31:0] UNITY = 32'h20000000;
    reg [415:0] bank;
    reg [1:0] skip;
    reg busy, error_seen;
    reg [15:0] tag;
    wire accept = valid && ready;
    wire gain_valid, fir_valid, iir_valid;
    wire gain_clip, fir_clip, iir_clip, pcm_clip, mac_clip;
    wire fir_ready, iir_ready;
    wire signed [17:0] gain;
    wire signed [23:0] scaled, pcm;
    wire signed [31:0] filtered, equalized;
    wire signed [63:0] total;
    assign ready = !rst && !busy && !write_coeff && fir_ready && iir_ready;
    assign sum_word = total[16*word_select +: 16];

    gain_ramp ramp(clk,rst,accept,target,step,gain);
    sample_gain scale(clk,rst,accept,bypass[0],sample,gain,gain_valid,scaled,gain_clip);
    mix_mac #(24,18,64) wide(clk,rst,accept,first,sample,gain,total,mac_clip);
    stream_fir #(8) fir(clk,rst,gain_valid,skip[0],fir_ready,
                       {{4{scaled[23]}},scaled,4'b0},bank[255:0],fir_valid,filtered,fir_clip);
    stream_biquad iir(clk,rst,fir_valid,skip[1],iir_ready,filtered,bank[415:256],
                       iir_valid,equalized,iir_clip);
    round_sat #(32,4,24) convert(equalized,pcm,pcm_clip);
    peak_rms meter(clk,rst,out_valid,result,tag,snapshot,last_tag,peak,rms);

    always @(posedge clk) begin
        if (rst) begin
            bank <= {128'b0,UNITY,224'b0,UNITY};
            skip <= 0;
            busy <= 0;
            error_seen <= 0;
            out_valid <= 0;
            result <= 0;
            clipped <= 0;
            tag <= 0;
        end else begin
            if (write_coeff && !busy && address < 13)
                bank[32*address +: 32] <= coeff;
            if (accept) begin
                busy <= 1;
                skip <= bypass[2:1];
                error_seen <= 0;
            end
            if (gain_clip || mac_clip || fir_clip) error_seen <= 1;
            out_valid <= iir_valid;
            clipped <= iir_valid && (error_seen || iir_clip || pcm_clip);
            if (iir_valid) begin
                busy <= 0;
                result <= pcm;
            end
            if (out_valid) tag <= tag + 1'b1;
        end
    end
endmodule
