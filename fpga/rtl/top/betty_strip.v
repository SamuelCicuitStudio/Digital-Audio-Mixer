// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// The integrated system uses MONO=1, one independent strip per input.
// MONO=0 retains the original linked design for the Phase 2 regression.
// A complete bank must be accepted before audio starts.
module betty_strip #(parameter MONO=0) (
    input wire clk, rst, valid, bypass,
    input wire signed [23:0] left, right, sidechain,
    input wire cfg_write, cfg_commit,
    input wire [9:0] cfg_addr,
    input wire [31:0] cfg_data,
    output wire ready, configured, pending, fault, bank,
    output reg out_valid, overload,
    output reg signed [23:0] out_l, out_r,
    output reg [16:0] applied_gain,
    output wire signed [31:0] post_eq,
    output wire [18:0] monitor
);
    reg busy;
    reg [5:0] mix;
    reg signed [23:0] dry_l, dry_r, key;
    wire clear_state;
    wire flush = rst || clear_state;
    assign ready = !busy && !flush && configured;
    wire accept = valid && ready;
    wire [415:0] settings;
    wire wr_eq, wr_gain;
    wire [4:0] row;
    wire [159:0] coeff;
    wire [5:0] fade;
    wire [9:0] gain_addr;
    wire eq_done, eq_clip, dyn_done;
    wire signed [31:0] l,r,kl,kr;
    wire [16:0] gain;
    wire signed [23:0] result_l,result_r;
    wire clip_l,clip_r;
    reg [2:0] entry;
    reg [7:0] exit_pipe;
    wire finish = exit_pipe[7];
    reg signed [41:0] trim_l,trim_r;
    reg signed [31:0] input_l,input_r;
    wire signed [17:0] trim = settings[369:352];
    wire signed [31:0] trimmed_l,trimmed_r;
    round_sat #(42,11,32) trim1(.value(trim_l),.result(trimmed_l));
    round_sat #(42,11,32) trim2(.value(trim_r),.result(trimmed_r));

    strip_bank #(MONO) controls(clk,rst,cfg_write,cfg_commit,cfg_addr,cfg_data,accept,finish,
                        fault,configured,bank,clear_state,pending,fade,
                        wr_eq,row,coeff,settings,wr_gain,gain_addr);
    strip_eq #(MONO) eq(clk,flush,entry[2],bank,input_l,input_r,wr_eq,row,coeff,
                eq_done,eq_clip,l,r,kl,kr);
    // No signal from another input reaches this mono detector.
    linked_dynamics dynamics(clk,flush,eq_done,bank,l,MONO ? 32'd0 : r,kl,MONO ? 32'd0 : kr,key,settings,
                              wr_gain,gain_addr,cfg_data[15:0],dyn_done,gain,monitor);
    assign post_eq=l;
    strip_output channel_l(clk,l,dry_l,gain,mix,fade,result_l,clip_l);
    generate if (MONO) begin: independent
        assign result_r=0;
        assign clip_r=0;
    end else begin: paired
        strip_output channel_r(clk,r,dry_r,gain,mix,fade,result_r,clip_r);
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            busy <= 0;
            mix <= 32;
            entry <= 0;
            exit_pipe <= 0;
            out_valid <= 0;
            out_l <= 0;
            out_r <= 0;
            overload <= 0;
            applied_gain <= 32768;
        end else begin
            out_valid <= finish;
            overload <= finish && (eq_clip || clip_l || clip_r);
            entry <= {entry[1:0],accept};
            exit_pipe <= {exit_pipe[6:0],dyn_done};
            if (accept) begin
                busy <= 1;
                dry_l <= left;
                dry_r <= right;
                key <= sidechain;
                if (bypass && mix!=0) mix <= mix-1'b1;
                if (!bypass && mix!=32) mix <= mix+1'b1;
                trim_l <= left*trim;
                trim_r <= right*trim;
            end
            input_l <= trimmed_l;
            input_r <= trimmed_r;
            if (finish) begin
                busy <= 0;
                out_l <= result_l;
                out_r <= result_r;
                applied_gain <= gain;
            end
        end
    end
endmodule
