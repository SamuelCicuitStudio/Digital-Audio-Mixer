// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Sequential, inactive-bank configuration. The strobe at address zero starts
// a new transaction. Commit is a separate cycle after a full 560-word legacy or 585-word mono upload.
module strip_bank #(parameter MONO=0) (
    input wire clk, rst, wr, commit,
    input wire [9:0] addr,
    input wire [31:0] data,
    input wire accept, finish,
    output reg fault, configured, bank, clear_state,
    output wire pending,
    output reg [5:0] fade,
    output wire write_row,
    output wire [4:0] row,
    output wire [159:0] coefficients,
    output reg [415:0] settings,
    output wire write_gain,
    output wire [9:0] gain_address
);
    localparam BASE=MONO ? 60 : 35;
    localparam TABLE=BASE+13;
    localparam WORDS=TABLE+512;
    // Every accepted upload replaces all 13 words. Keep the active
    // settings in flops so the coefficient bank select is off live arithmetic.
    reg [415:0] staged;
    reg [9:0] expected;
    reg [3:0] section;
    reg [2:0] word_id;
    reg [127:0] group;
    reg [1:0] transition;
    reg [23:0] open_code;
    wire signed [33:0] neg_a1 = {{2{group[127]}},group[127:96]};
    wire signed [33:0] neg_a2 = {{2{data[31]}},data};
    wire signed [33:0] unity = 34'sd536870912;
    // Parallel widened sums avoid a second serial carry chain. The bounds
    // stay strict on both sides, including the minimum signed coefficient.
    wire signed [33:0] upper = neg_a2+neg_a1;
    wire signed [33:0] lower = neg_a2-neg_a1;
    wire legal_poles = neg_a2 > -unity && upper < unity && lower < unity;
    wire index_ok = addr==0 || (addr==expected && addr<WORDS);
    wire bad_params = (addr==BASE && data>31) ||
                      (addr==(BASE+1) && data>8388607) ||
                      (addr==(BASE+2) && data>open_code) ||
                      ((addr==(BASE+3) || addr==(BASE+7) || addr==(BASE+10)) && data>65535) ||
                      (addr==(BASE+4) && (!data[15:0] || !data[31:16])) ||
                      ((addr==(BASE+5) || addr==(BASE+6) || addr==(BASE+9)) && data>8388607) ||
                      (addr==(BASE+8) && (data<32768 || data>131071)) ||
                      (addr==(BASE+9) && data==0) || (addr==(BASE+11) && data>262143) ||
                      (addr==(BASE+12) && data!=0) || (addr>=TABLE && data>32768);
    wire bad = !index_ok || bad_params ||
               (addr!=0 && addr<BASE && word_id==4 && !legal_poles);
    wire store = wr && !commit && !pending && !bad && !rst;
    assign pending = transition!=0;
    assign coefficients = {data,group};
    assign row = {~bank,section};
    assign write_row = store && addr!=0 && addr<BASE && word_id==4;
    // This address range never contains coefficients or scalar settings.
    assign write_gain = wr && !commit && !pending && !rst && index_ok &&
                        addr>=TABLE && data<=32768;
    assign gain_address = {~bank,addr[8:0]-(MONO ? 9'd73 : 9'd48)};

    always @(posedge clk) begin
        // A rejected write invalidates the whole upload. Only a complete,
        // in-order upload can publish, and pending freezes its shadow.
        // This shift register is scratch only. A rejected upload clears
        // expected and requires a fresh address zero before any publish.
        // Keep the pole test off the reset/enable tree of all 128 bits.
        if (wr && !pending && !commit && addr<BASE)
            group <= {data,group[127:32]};
        if (wr && !pending && addr>=BASE && addr<TABLE)
            staged <= {data,staged[415:32]};
        if (rst) begin
            configured <= 0;
            bank <= 0;
            fault <= 0;
            transition <= 0;
            expected <= 0;
            word_id <= 0;
            section <= 0;
            clear_state <= 0;
            fade <= 32;
        end else begin
            fault <= 0;
            clear_state <= 0;
            if (wr || commit) begin
                if (pending || (wr && commit) || (wr && bad) || (commit && expected!=WORDS)) begin
                    fault <= 1;
                    expected <= 0;
                end else if (commit) begin
                    expected <= 0;
                    if (!configured) begin
                        configured <= 1;
                        bank <= ~bank;
                        settings <= staged;
                        clear_state <= 1;
                    end else if (MONO && addr==1) transition <= 3;
                    else transition <= 1;
                end else begin
                    expected <= addr + 1'b1;
                    if (addr==0) begin
                        section <= 0;
                        word_id <= 1;
                    end else if (addr<BASE) begin
                        if (word_id==4) begin
                            word_id <= 0;
                            section <= section + 1'b1;
                        end else word_id <= word_id + 1'b1;
                    end
                    if (addr==(BASE+1)) open_code <= data[23:0];
                end
            end
            // A live update retains filter histories and envelope states.
            // Apply only after a whole sample. The host must send small steps.
            if (transition==3 && finish) begin
                bank <= ~bank;
                settings <= staged;
                transition <= 0;
            end
            // Fade down and up only on accepted audio. Do not touch active
            // coefficients until the final zero-level sample completes.
            if (transition==1 && accept) fade <= fade - 1'b1;
            if (transition==1 && finish && fade==0) begin
                bank <= ~bank;
                settings <= staged;
                clear_state <= 1;
                transition <= 2;
            end
            if (transition==2 && accept) begin
                fade <= fade + 1'b1;
                if (fade==31) transition <= 0;
            end
        end
    end
endmodule
