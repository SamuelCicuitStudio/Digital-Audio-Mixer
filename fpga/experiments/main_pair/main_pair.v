// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Isolated post-sum stereo study. Both channels consume one 585-word preset.
// No connection to the issued top, no shared detector between mono inputs.
module main_pair(
    input wire clk,rst,valid,bypass,
    input wire signed [23:0] left,right,
    input wire cfg_write,cfg_commit,
    input wire [9:0] cfg_addr,
    input wire [31:0] cfg_data,
    output wire ready,configured,pending,fault,
    output reg out_valid,overload,
    output reg signed [23:0] out_l,out_r,
    output reg [16:0] applied_gain
);
    reg busy;
    reg signed [23:0] dry_l,dry_r;
    reg signed [41:0] prod_l,prod_r;
    reg signed [31:0] in_l,in_r;
    reg [5:0] mix;
    reg [2:0] entry;
    reg [7:0] tail;
    wire clear_state,bank,wr_eq,wr_gain,done_l,done_r,clip_l,clip_r;
    wire dyn_done,over_l,over_r;
    wire [415:0] settings;
    wire [4:0] row;
    wire [159:0] coeff;
    wire [9:0] gain_addr;
    wire [5:0] fade;
    wire [16:0] gain;
    wire signed [31:0] trim_l,trim_r,l,r,kl,kr;
    wire signed [23:0] result_l,result_r;
    wire signed [17:0] trim=settings[369:352];
    wire flush=rst || clear_state;
    wire accept=valid && ready;
    wire finish=tail[7];
    assign ready=!busy && !flush && configured;
    strip_bank #(1) control(clk,rst,cfg_write,cfg_commit,cfg_addr,cfg_data,
        accept,finish,fault,configured,bank,clear_state,pending,fade,
        wr_eq,row,coeff,settings,wr_gain,gain_addr);
    round_sat #(42,11,32) t1(.value(prod_l),.result(trim_l));
    round_sat #(42,11,32) t2(.value(prod_r),.result(trim_r));
    strip_eq #(1) eq_l(.clk(clk),.rst(flush),.start(entry[2]),.bank(bank),
        .in_l(in_l),.in_r(32'd0),.write_row(wr_eq),.row(row),.coefficients(coeff),
        .done(done_l),.clip(clip_l),.out_l(l),.key_l(kl),.out_r(),.key_r());
    strip_eq #(1) eq_r(.clk(clk),.rst(flush),.start(entry[2]),.bank(bank),
        .in_l(in_r),.in_r(32'd0),.write_row(wr_eq),.row(row),.coefficients(coeff),
        .done(done_r),.clip(clip_r),.out_l(r),.key_l(kr),.out_r(),.key_r());
    linked_dynamics detector(clk,flush,done_l && done_r,bank,l,r,kl,kr,24'd0,
        settings,wr_gain,gain_addr,cfg_data[15:0],dyn_done,gain,);
    strip_output side_l(clk,l,dry_l,gain,mix,fade,result_l,over_l);
    strip_output side_r(clk,r,dry_r,gain,mix,fade,result_r,over_r);
    always @(posedge clk) begin
        if (rst) begin
            busy<=0; mix<=32; entry<=0; tail<=0;
            out_valid<=0; overload<=0;
            out_l<=0; out_r<=0; applied_gain<=32768;
        end else begin
            entry<={entry[1:0],accept};
            tail<={tail[6:0],dyn_done};
            out_valid<=finish;
            overload<=finish && (clip_l || clip_r || over_l || over_r);
            if (accept) begin
                busy<=1;
                dry_l<=left; dry_r<=right;
                prod_l<=left*trim; prod_r<=right*trim;
                if (bypass && mix!=0) mix<=mix-1'b1;
                if (!bypass && mix!=32) mix<=mix+1'b1;
            end
            in_l<=trim_l; in_r<=trim_r;
            if (finish) begin
                busy<=0; out_l<=result_l; out_r<=result_r; applied_gain<=gain;
            end
        end
    end
endmodule
