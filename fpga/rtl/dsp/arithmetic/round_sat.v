// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// IN_BITS > DROP + OUT_BITS, DROP >= 1, OUT_BITS >= 2.
// Floor division and a positive remainder work for either sign.
module round_sat #(
    parameter IN_BITS=42, DROP=15, OUT_BITS=24
) (
    input wire signed [IN_BITS-1:0] value,
    output wire signed [OUT_BITS-1:0] result,
    output wire clipped
);
    localparam [DROP-1:0] HALF = {1'b1, {(DROP-1){1'b0}}};
    localparam signed [OUT_BITS-1:0] MINIMUM = {1'b1, {(OUT_BITS-1){1'b0}}};
    localparam signed [OUT_BITS-1:0] MAXIMUM = {1'b0, {(OUT_BITS-1){1'b1}}};
    wire [DROP-1:0] remainder = value[DROP-1:0];
    wire increment = (remainder > HALF) || ((remainder == HALF) && value[DROP]);
    wire signed [IN_BITS-DROP:0] floor_value = {value[IN_BITS-1],value[IN_BITS-1:DROP]};
    wire signed [IN_BITS-DROP:0] rounded = floor_value + $signed({1'b0,increment});
    wire over = rounded > MAXIMUM;
    wire under = rounded < MINIMUM;
    assign clipped = over || under;
    assign result = over ? MAXIMUM : under ? MINIMUM : rounded[OUT_BITS-1:0];
endmodule
