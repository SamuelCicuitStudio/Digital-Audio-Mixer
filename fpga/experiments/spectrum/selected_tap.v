// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Passive observer in the mixer clock domain. One copy per completed
// meter scan. The scanner has no ready input, so display loss is local.
module selected_tap(
    input wire clk, rst, start,
    input wire [31:0] tag,
    input wire enable,
    input wire [5:0] request,
    input wire sample_valid,
    input wire [5:0] lane,
    input wire [23:0] pcm,
    input wire finish,
    input wire ready,
    output reg valid,
    output reg [31:0] out_tag,
    output reg [5:0] out_lane,
    output reg [23:0] out_pcm,
    output reg [31:0] drops
);
    reg active, found;
    reg [31:0] frame;
    reg [5:0] source;
    reg [23:0] held;
    wire hit = sample_valid && lane == source;
    wire lost = (start && active) ||
        (!start && finish && active && (!(found || hit) || (valid && !ready)));

    always @(posedge clk) begin
        if (rst) begin
            valid <= 0;
            active <= 0;
            found <= 0;
            drops <= 0;
            out_tag <= 0;
            out_lane <= 0;
            out_pcm <= 0;
        end else begin
            if (valid && ready) valid <= 0;
            if (lost && !(&drops)) drops <= drops + 1'b1;

            // Same priority as meter_bank. A restart invalidates the
            // provisional copy even if the last lane was already seen.
            if (start) begin
                active <= enable && request < 50;
                found <= 0;
                source <= request;
                frame <= tag;
            end else if (active) begin
                if (hit) begin
                    held <= pcm;
                    found <= 1;
                end
                if (finish) begin
                    active <= 0;
                    if ((found || hit) && (!valid || ready)) begin
                        out_lane <= source;
                        out_tag <= frame;
                        out_pcm <= hit ? pcm : held;
                        valid <= 1;
                    end
                end
            end
        end
    end
endmodule
