// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// B31 laboratory datapath. main_node wraps audio records only. Management
// grants remain bit-transparent. Hold the PA assignment fixed until reset.
module main_stage(
    input wire clk,rst,tick,dispatch,clear,grant_window,
    input wire [63:0] tag,
    input wire [31:0] epoch,
    input wire [15:0] generation,
    input wire [2:0] units,position,owner,
    input wire wet_start,
    input wire [11:0] enabled,wet_valid,
    input wire [287:0] wet,
    input wire [215:0] pan_l,pan_r,
    input wire [21:0] from_line,from_group,
    input wire accept_a,accept_b,
    output wire [21:0] to_group,to_line,
    input wire write_cfg,commit,
    input wire [9:0] addr,
    input wire [31:0] data,
    output wire [47:0] main,
    output reg fault
);
    wire [21:0] decoded,encoded;
    wire valid,clipped;
    wire signed [23:0] sum_l,sum_r;
    assign to_group=grant_window ? from_line : decoded;
    assign to_line=grant_window ? from_group : encoded;

    main_node collect(clk,clear,dispatch,1'b1,tag,epoch,generation,16'd1,
        units,position,owner,wet_start,enabled,wet_valid,wet,pan_l,pan_r,
        grant_window ? 11'd0 : from_line[10:0],
        grant_window ? 11'd0 : from_line[21:11],
        from_group[10:0],from_group[21:11],accept_a,accept_b,
        decoded[10:0],decoded[21:11],encoded[10:0],encoded[21:11],
        valid,clipped,sum_l,sum_r);

    wire ready,configured,pending,error,done,overload;
    wire signed [23:0] left,right;
    wire [16:0] gain;
    main_pair pair(clk,rst,valid,1'b0,sum_l,sum_r,write_cfg,commit,addr,data,
                   ready,configured,pending,error,done,overload,left,right,gain);
    reg [47:0] held;
    reg fresh,started,awaiting;
    wire responsible=position==owner;
    assign main=(fresh && responsible && !clear && !fault) ? held : 48'd0;
    // No stale fallback. A late result, missing frame after acquisition
    // or revoked line invalidates this experiment until a complete restart.
    always @(posedge clk) begin
        if(rst) begin
            fresh<=0; awaiting<=0; started<=0; fault<=0; held<=0;
        end else begin
            if(error || (clear && started)) fault<=1;
            if(tick) begin
                if(started && !fresh) fault<=1;
                fresh<=0;
            end
            if(valid) begin
                if(!responsible || !ready || !configured || pending ||
                   awaiting || fresh || tick) fault<=1;
                started<=1;
                awaiting<=1;
            end
            if(done) begin
                if(!responsible || !awaiting || fresh || tick || clear) fault<=1;
                awaiting<=0;
                fresh<=1;
                held<={right,left};
            end
        end
    end
endmodule
