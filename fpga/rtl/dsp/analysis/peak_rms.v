// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Signed PCM24, unsigned magnitudes. Non-overlapping windows of 2^LOG_N samples.
// LOG_N >= 5 leaves room for 24 radix-2 square root steps even at full rate.
// Publish the last accepted sample tag and floor(sqrt(sum(x*x)/N)) together.
module peak_rms #(parameter LOG_N=6) (
    input wire clk, rst, valid,
    input wire signed [23:0] sample,
    input wire [15:0] tag,
    output reg snapshot,
    output reg [15:0] last_tag,
    output reg [23:0] peak, rms
);
    reg [2:0] pending;
    reg [23:0] mag0, mag1, mag2;
    reg [15:0] tag0, tag1, tag2;
    reg [23:0] hi, lo, mixed;
    reg [47:0] square;
    reg [LOG_N-1:0] count;
    reg [47+LOG_N:0] energy;
    reg [23:0] maximum, saved_peak;
    reg [15:0] saved_tag;
    wire [47+LOG_N:0] added = energy + square;
    wire [23:0] new_max = (mag2 > maximum) ? mag2 : maximum;

    // Bring down one pair of radicand bits at a time and append one root bit.
    reg [47:0] radicand;
    reg [24:0] remainder;
    reg [23:0] root;
    reg [4:0] left;
    wire [26:0] dividend = {remainder,radicand[47:46]};
    wire [26:0] divisor = {1'b0,root,2'b01};
    wire [27:0] difference = {1'b0,dividend} - {1'b0,divisor};
    wire [23:0] next_root = {root[22:0],!difference[27]};

    always @(posedge clk) begin
        mag0 <= sample[23] ? -sample : sample;
        tag0 <= tag;
        mag1 <= mag0;
        tag1 <= tag0;
        lo <= mag0[11:0] * mag0[11:0];
        hi <= mag0[23:12] * mag0[23:12];
        mixed <= mag0[11:0] * mag0[23:12];
        mag2 <= mag1;
        tag2 <= tag1;
        square <= {hi,lo} + {mixed,13'b0};
        if (rst) begin
            pending <= 0;
            energy <= 0;
            count <= 0;
            maximum <= 0;
            left <= 0;
            peak <= 0;
            rms <= 0;
            last_tag <= 0;
            snapshot <= 0;
        end else begin
            pending <= {pending[1:0],valid};
            snapshot <= 0;
            if (pending[2]) begin
                count <= count + 1'b1;
                energy <= added;
                maximum <= new_max;
                if (&count) begin
                    energy <= 0;
                    maximum <= 0;
                    saved_peak <= new_max;
                    saved_tag <= tag2;
                    radicand <= added[47+LOG_N:LOG_N];
                    root <= 0;
                    remainder <= 0;
                    left <= 24;
                end
            end
            if (left != 0) begin
                left <= left - 1'b1;
                radicand <= radicand << 2;
                root <= next_root;
                remainder <= difference[27] ? dividend[24:0] : difference[24:0];
                if (left == 1) begin
                    peak <= saved_peak;
                    rms <= next_root;
                    last_tag <= saved_tag;
                    snapshot <= 1;
                end
            end
        end
    end
endmodule
