// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Fixed four-frame reorder window. The incoming timestamp also identifies
// the sequence. The current edge is too late for the sample being emitted.
module playout #(parameter N=12)(
    input wire clk,rst,tick,
    input wire [63:0] cursor,
    input wire incoming,
    input wire [63:0] tag,
    input wire [24*N-1:0] pcm,
    output reg [24*N-1:0] playback,
    output reg valid,
    output reg [31:0] lost,rejected,
    output reg [2:0] high
);
    reg [3:0] filled;
    reg [24*N-1:0] audio[0:3];
    reg [63:0] stamps[0:3];
    wire [2:0] level={2'b0,filled[0]}+filled[1]+filled[2]+filled[3];
    wire [1:0] current=cursor[1:0];
    wire [1:0] dest=tag[1:0];
    wire [63:0] delta=tag-cursor;
    wire refuse=delta>=4 || (tick && dest==current) || filled[dest];
    always @(posedge clk) begin
        if(incoming && !refuse) begin audio[dest]<=pcm; stamps[dest]<=tag; end
        if(rst) begin
            filled<=0; lost<=0; rejected<=0;
            valid<=0; playback<=0; high<=0;
        end else begin
            valid<=0;
            if(level>high) high<=level;
            if(incoming) begin
                if(refuse) rejected<=rejected+1'b1;
                else filled[dest]<=1;
            end
            if(tick) begin
                filled[current]<=0;
                if(filled[current] && stamps[current]==cursor) begin
                    playback<=audio[current]; valid<=1;
                end else begin
                    lost<=lost+1'b1; playback<=0;
                end
            end
        end
    end
endmodule
