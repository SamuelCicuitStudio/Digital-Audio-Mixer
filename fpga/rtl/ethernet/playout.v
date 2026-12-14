// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Timestamp-indexed reorder window. Reset on any cursor discontinuity.
// AW=2 preserves the isolated MAC profile. The integrated PCM72 port uses 8.
// The current edge is too late for the sample being emitted.
module playout #(parameter N=12, AW=2)(
    input wire clk,rst,tick,
    input wire [63:0] cursor,
    input wire incoming,
    input wire [63:0] tag,
    input wire [24*N-1:0] pcm,
    output wire [24*N-1:0] playback,
    output reg valid,
    output reg [31:0] lost,rejected,
    output reg [AW:0] high,level,
    output reg [31:0] late,duplicate
);
    localparam DEPTH=1<<AW;
    reg [DEPTH-1:0] filled;
    reg [24*N-1:0] audio[0:DEPTH-1];
    reg [63:0] stamps[0:DEPTH-1];
    reg [24*N-1:0] payload;
    reg held;
    wire [AW-1:0] current=cursor[AW-1:0];
    wire [AW-1:0] dest=tag[AW-1:0];
    wire [63:0] delta=tag-cursor;
    wire old=delta[63] || (tick && tag==cursor);
    wire outside=|delta[63:AW];
    wire refuse=outside || (tick && dest==current) || filled[dest];
    wire accepted=incoming && !refuse;
    wire retire=tick && filled[current];
    wire hit=filled[current] && stamps[current]==cursor;
    assign playback=held ? payload : 0;
    // No reset on sample memory. Only the validity bitmap owns its contents.
    always @(posedge clk) begin
        // Writes during reset are unobservable. The bitmap is synchronously
        // cleared and every future set replaces both data and stamp.
        if(accepted) begin audio[dest]<=pcm; stamps[dest]<=tag; end
        if(tick) payload<=audio[current];
    end
    always @(posedge clk) begin
        if(rst) begin
            filled<=0; lost<=0; rejected<=0; late<=0; duplicate<=0;
            valid<=0; held<=0; level<=0; high<=0;
        end else begin
            valid<=tick && hit;
            if(level>high) high<=level;
            if(accepted && !retire) level<=level+1'b1;
            if(retire && !accepted) level<=level-1'b1;
            if(incoming && refuse) begin
                rejected<=rejected+1'b1;
                if(old) late<=late+1'b1;
                else if(!outside && filled[dest]) duplicate<=duplicate+1'b1;
            end
            if(accepted) filled[dest]<=1;
            if(tick) begin
                filled[current]<=0;
                held<=hit;
                if(!hit) lost<=lost+1'b1;
            end
        end
    end
endmodule
