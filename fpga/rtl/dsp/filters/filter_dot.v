// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// N signed Q5.27 x Q3.29 products, one issue per clock. N >= 1.
// Capture packed operands atomically, index 0 in least significant word.
// An input accepted at edge t returns at t+N+4. No downstream backpressure.
module filter_dot #(parameter N=5, SAVE_ERROR=0) (
    input wire clk, rst, valid,
    output wire ready,
    input wire [32*N-1:0] samples, coeffs,
    output reg out_valid,
    output reg signed [31:0] result,
    output reg clipped
);
    function integer bits_for;
        input integer count;
        begin
            bits_for = 0;
            while (count > 0) begin
                count = count >> 1;
                bits_for = bits_for + 1;
            end
        end
    endfunction
    localparam CW = bits_for(N);
    localparam AW = 64 + bits_for(N-1);
    reg [CW-1:0] remaining;
    reg [32*N-1:0] xs, ks;
    reg busy;
    reg [3:0] last;
    reg [2:0] active;
    reg signed [AW-1:0] acc;
    reg signed [29:0] residue;
    assign ready = !busy && !rst;

    // Signed 32x32 multiplication using four 17x17 or smaller partial products.
    wire signed [16:0] xl = {1'b0,xs[15:0]};
    wire signed [15:0] xh = xs[31:16];
    wire signed [16:0] kl = {1'b0,ks[15:0]};
    wire signed [15:0] kh = ks[31:16];
    reg signed [33:0] ll, lh, hl, hh;
    reg signed [34:0] middle;
    reg signed [63:0] ends, product;
    wire signed [63:0] shifted = {{13{middle[34]}},middle,16'b0};
    wire signed [31:0] rounded;
    wire overflow;
    round_sat #(AW,29,32) quantize(acc,rounded,overflow);

    always @(posedge clk) begin
        ll <= xl * kl;
        lh <= xl * kh;
        hl <= xh * kl;
        hh <= xh * kh;
        middle <= lh + hl;
        ends <= {hh[31:0],ll[31:0]};
        product <= ends + shifted;
        if (rst) begin
            remaining <= 0;
            busy <= 0;
            last <= 0;
            active <= 0;
            residue <= 0;
            result <= 0;
            clipped <= 0;
            out_valid <= 0;
        end else begin
            active <= {active[1:0],remaining != 0};
            last <= {last[2:0],remaining == 1};
            out_valid <= last[3];
            clipped <= last[3] && overflow;
            if (valid && ready) begin
                remaining <= N;
                xs <= samples;
                ks <= coeffs;
                busy <= 1;
                acc <= SAVE_ERROR ? residue : 0;
            end else if (remaining != 0) begin
                remaining <= remaining - 1'b1;
                xs <= xs >> 32;
                ks <= ks >> 32;
            end
            if (active[2]) acc <= acc + product;
            if (last[3]) begin
                busy <= 0;
                result <= rounded;
                // Low 30 bits of acc - (rounded << 29) form a signed remainder.
                if (SAVE_ERROR && !overflow)
                    residue <= {acc[29] ^ rounded[0],acc[28:0]};
                else residue <= 0;
            end
        end
    end
endmodule
