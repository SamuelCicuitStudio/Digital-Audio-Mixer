// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Combinational equivalence check. Magnitude first, then restore sign.
// The extra bit keeps abs(most negative) positive.
module round_miter #(parameter W=33, F=4, N=24, BAD_TIE=0)(
    input wire [W-1:0] value, output wire mismatch
);
    wire [N-1:0] observed;
    wire clip;
    round_sat #(W,F,N) dut(value,observed,clip);
    wire negative=value[W-1];
    wire [W:0] extended={negative,value};
    wire [W:0] magnitude=negative ? -extended : extended;
    wire [W:0] quotient=magnitude >> F;
    wire [W:0] rounded=quotient+
        (magnitude[F-1] && ((|magnitude[F-2:0]) || quotient[0] || BAD_TIE!=0));
    wire [W:0] unit={{W{1'b0}},1'b1};
    wire [W:0] limit=(unit<<(N-1))-(negative ? 0 : 1);
    wire overflow=rounded>limit;
    wire [W:0] bounded=overflow ? limit : rounded;
    wire [W:0] expected=negative ? -bounded : bounded;
    assign mismatch=clip!=overflow || observed!=expected[N-1:0];
endmodule
