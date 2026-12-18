// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Timestamp-indexed reorder window. Reset on any cursor discontinuity.
// AW=2 preserves the isolated MAC profile. The integrated PCM72 port uses 8.
// The current edge is too late for the sample being emitted.
module playout #(parameter N=12, AW=2, STREAM=0)(
    input wire clk,rst,tick,
    input wire [63:0] cursor,
    input wire incoming,
    input wire [63:0] tag,
    input wire [(STREAM ? 40 : 24*N)-1:0] pcm,
    output wire [(STREAM ? 25 : 24*N)-1:0] playback,
    output reg valid,
    output reg [31:0] lost,rejected,
    output reg [AW:0] high,level,
    output reg [31:0] late,duplicate
);
    localparam DEPTH=1<<AW;
    reg [DEPTH-1:0] filled;
    reg [63:0] stamps[0:DEPTH-1];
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
    always @(posedge clk) if(accepted) stamps[dest]<=tag;
    generate if(STREAM) begin: streamed
        // PCM72, AW=8. Write speculative words into the inactive copy of
        // their timestamp row. A duplicate or invalid packet cannot change
        // the selected copy. Commit changes one bit after CRC and admission.
        reg [255:0] bank;
        reg [23:0] audio [0:65535];
        reg [8:0] row;
        reg [6:0] slot;
        reg [23:0] fetched,delayed,sample_word;
        reg dispatch_valid;
        wire [7:0] address=pcm[38:31];
        reg [15:0] write_addr;
        reg [23:0] data;
        reg we;
        always @(posedge clk) begin
            if(rst) bank<=0;
            else if(accepted) bank[dest]<=~bank[dest];
            write_addr<={address,~bank[address],pcm[30:24]};
            data<=pcm[23:0]; we<=pcm[39] && !rst;
            if(we) audio[write_addr]<=data;
            if(tick) begin
                row<={current,bank[current]};
                slot<=0;
            end else if(slot<72) slot<=slot+1'b1;
            fetched<=audio[{row,slot}];
            delayed<=fetched;
            sample_word<=delayed;
            // LINK snapshots at clock 3. The mixer samples held separately
            // at clock 8, including a permission loss between these edges.
            if(slot==2) dispatch_valid<=held;
        end
        assign playback={held,dispatch_valid ? sample_word : 24'd0};
    end else begin: parallel_words
        reg [24*N-1:0] audio[0:DEPTH-1];
        reg [24*N-1:0] payload;
        assign playback=held ? payload : 0;
        always @(posedge clk) begin
            if(accepted) audio[dest]<=pcm;
            if(tick) payload<=audio[current];
        end
    end endgenerate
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
