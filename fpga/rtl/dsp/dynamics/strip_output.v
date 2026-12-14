// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Gain, dry/wet bypass and scene ramp. All data may change only after output.
module strip_output (
    input wire clk,
    input wire signed [31:0] wet,
    input wire signed [23:0] dry,
    input wire [16:0] gain,
    input wire [5:0] mix, fade,
    output wire signed [23:0] pcm,
    output wire clipped
);
    reg signed [34:0] hi, lo;
    reg signed [49:0] product;
    wire signed [23:0] processed;
    wire saturating;
    round_sat #(50,19,24) to_pcm(product,processed,saturating);
    reg signed [23:0] limited;
    reg signed [30:0] x, y;
    reg signed [31:0] combined;
    reg signed [38:0] scaled;
    reg [4:0] overload;
    wire too_loud;
    always @(posedge clk) begin
        hi <= $signed(wet[31:16]) * $signed({1'b0,gain});
        lo <= $signed({1'b0,wet[15:0]}) * $signed({1'b0,gain});
        product <= (hi <<< 16) + lo;
        limited <= processed;
        x <= dry * $signed({1'b0,6'd32-mix});
        y <= limited * $signed({1'b0,mix});
        combined <= x+y;
        scaled <= combined * $signed({1'b0,fade});
        overload <= {overload[3:0],saturating};
    end
    round_sat #(39,10,24) blend(scaled,pcm,too_loud);
    assign clipped = (mix!=0 && overload[3]) || too_loud;
endmodule
