// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Sequential, inactive-bank configuration. The strobe at address zero starts
// a new transaction. Commit is a separate cycle after all 560 words.
module strip_bank (
    input wire clk, rst, wr, commit,
    input wire [9:0] addr,
    input wire [31:0] data,
    input wire accept, finish,
    output reg fault, configured, bank, clear_state,
    output wire pending,
    output reg [5:0] fade,
    output wire write_row,
    output wire [3:0] row,
    output wire [159:0] coefficients,
    output wire [415:0] settings,
    output wire write_gain,
    output wire [9:0] gain_address
);
    reg [415:0] parameters [0:1];
    reg [9:0] expected;
    reg [2:0] section, word_id;
    reg [127:0] group;
    reg [1:0] transition;
    reg [23:0] open_code;
    wire signed [33:0] neg_a1 = {{2{group[127]}},group[127:96]};
    wire signed [33:0] neg_a2 = {{2{data[31]}},data};
    wire signed [33:0] unity = 34'sd536870912;
    wire signed [33:0] bound = unity-neg_a2;
    wire legal_poles = neg_a2 > -unity && neg_a1 < bound && neg_a1 > -bound;
    wire index_ok = addr==0 || (addr==expected && addr<560);
    wire bad_params = (addr==35 && data>31) ||
                      (addr==36 && data>8388607) ||
                      (addr==37 && data>open_code) ||
                      ((addr==38 || addr==42 || addr==45) && data>65535) ||
                      (addr==39 && (!data[15:0] || !data[31:16])) ||
                      ((addr==40 || addr==41 || addr==44) && data>8388607) ||
                      (addr==43 && (data<32768 || data>131071)) ||
                      (addr==44 && data==0) || (addr==46 && data>262143) ||
                      (addr==47 && data!=0) || (addr>=48 && data>32768);
    wire bad = !index_ok || bad_params ||
               (addr!=0 && addr<35 && word_id==4 && !legal_poles);
    wire store = wr && !commit && !pending && !bad && !rst;
    assign pending = transition!=0;
    assign coefficients = {data,group};
    assign row = {~bank,section};
    assign write_row = store && addr!=0 && addr<35 && word_id==4;
    assign write_gain = store && addr>=48;
    assign gain_address = {~bank,addr[8:0]-9'd48};
    assign settings = parameters[bank];

    always @(posedge clk) begin
        if (store && addr>=35 && addr<48)
            parameters[~bank] <= {data,parameters[~bank][415:32]};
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
                if (pending || (wr && commit) || (wr && bad) || (commit && expected!=560)) begin
                    fault <= 1;
                    expected <= 0;
                end else if (commit) begin
                    expected <= 0;
                    if (!configured) begin
                        configured <= 1;
                        bank <= ~bank;
                        clear_state <= 1;
                    end else transition <= 1;
                end else begin
                    expected <= addr + 1'b1;
                    if (addr==0) begin
                        group <= {data,96'b0};
                        section <= 0;
                        word_id <= 1;
                    end else if (addr<35) begin
                        group <= {data,group[127:32]};
                        if (word_id==4) begin
                            word_id <= 0;
                            section <= section + 1'b1;
                        end else word_id <= word_id + 1'b1;
                    end
                    if (addr==36) open_code <= data[23:0];
                end
            end
            // Fade down and up only on accepted audio. Do not touch active
            // coefficients until the final zero-level sample completes.
            if (transition==1 && accept) fade <= fade - 1'b1;
            if (transition==1 && finish && fade==0) begin
                bank <= ~bank;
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
