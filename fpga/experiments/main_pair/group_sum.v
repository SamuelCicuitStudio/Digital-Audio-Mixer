// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Isolated proposal. Upstream supplies validated, ordered contributions.
// One start cycle, six positions (including empty ones), one result cycle.
// keep must stay high through the result. Low cancels in-flight delivery.
module group_sum(
    input wire clk, rst, keep, start,
    input wire [2:0] units,
    input wire present,
    input wire signed [44:0] left, right,
    output reg valid,
    output reg signed [23:0] pcm_l, pcm_r,
    output reg clipped
);
    reg [2:0] index, size;
    reg run;
    reg signed [47:0] sum_l, sum_r;
    wire signed [23:0] result_l, result_r;
    wire clip_l, clip_r;
    wire expected_member = index < size;
    wire intact = expected_member == present &&
                  (present || (left == 0 && right == 0));
    round_sat #(48,15,24) l(sum_l,result_l,clip_l);
    round_sat #(48,15,24) r(sum_r,result_r,clip_r);

    always @(posedge clk) begin
        valid <= 0;
        pcm_l <= 0;
        pcm_r <= 0;
        clipped <= 0;
        if (rst || !keep) begin
            run <= 0;
        end else if (start) begin
            // An overlapping start aborts both requests.
            run <= !run && units > 0 && units <= 6;
            index <= 0;
            size <= units;
            sum_l <= 0;
            sum_r <= 0;
        end else if (run && index == 6) begin
            run <= 0;
            valid <= 1;
            pcm_l <= result_l;
            pcm_r <= result_r;
            clipped <= clip_l || clip_r;
        end else if (run) begin
            run <= intact;
            index <= index + 1'b1;
            sum_l <= sum_l + $signed({{3{left[44]}},left});
            sum_r <= sum_r + $signed({{3{right[44]}},right});
        end
    end
endmodule
