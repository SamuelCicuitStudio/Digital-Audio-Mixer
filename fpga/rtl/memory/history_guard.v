// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One optional history read per frame. A pending request is held until the
// adapter accepts it. A new local frame never waits. The adapter must share
// reset or advance the generation to prevent aliasing after cancellation.
module history_guard #(parameter BASE=0, BYTES=4096) (
    input wire clk,rst,tick,enable,
    input wire [31:0] dry,offset,
    input wire [31:0] generation,frame,
    output reg request,
    input wire ready,
    output reg [31:0] address,
    output reg [63:0] tag,
    input wire response,error,
    input wire [63:0] return_tag,
    input wire [31:0] payload,
    output reg strobe,wet,
    output reg [31:0] result,
    output reg [31:0] bypassed,discarded,invalid
);
    reg active,want,accepted,available;
    reg [63:0] expected;
    reg [31:0] stored,processed;
    wire allowed=offset[1:0]==0 && offset<=BYTES-4;
    wire match=active && want && accepted && expected==return_tag && expected[63:32]==generation;
    wire use_effect=available && expected[63:32]==generation;
    always @(posedge clk) begin
        if(rst) begin
            request<=0; active<=0; accepted<=0; available<=0; want<=0;
            strobe<=0; wet<=0; result<=0; bypassed<=0; discarded<=0; invalid<=0;
        end else begin
            strobe<=tick && active;
            if(request && ready) begin
                request<=0;
                if(tag==expected) accepted<=1;
            end
            if(response) begin
                if(!tick && match && !error && !available) begin
                    available<=1; processed<=payload;
                end else discarded<=discarded+1'b1;
            end
            if(tick) begin
                result<=use_effect ? processed : stored;
                wet<=use_effect;
                if(active && want && !use_effect) bypassed<=bypassed+1'b1;
                if(enable && !allowed) invalid<=invalid+1'b1;
                active<=1; want<=enable;
                expected<={generation,frame};
                stored<=dry; accepted<=0; available<=0;
                if(enable && allowed && (!request || ready)) begin
                    request<=1; address<=BASE+offset;
                    tag<={generation,frame};
                end
            end
        end
    end
endmodule
