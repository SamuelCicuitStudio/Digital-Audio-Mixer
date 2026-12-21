// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// MONO executes DC, high-pass, eight parametric sections, low-pass and
// a separate de-esser detector. The Phase 2 fixture uses two shorter chains.
module strip_eq #(parameter MONO=0) (
    input wire clk, rst, start, bank,
    input wire signed [31:0] in_l, in_r,
    input wire write_row,
    input wire [4:0] row,
    input wire [159:0] coefficients,
    output reg done, clip,
    output reg signed [31:0] out_l, out_r, key_l, key_r
);
    reg [159:0] coeff_mem [0:31];
    // Stage a complete accepted write locally. The upstream pole test must
    // not drive every block RAM write enable in the same cycle.
    reg write_pending;
    reg [4:0] write_address;
    reg [159:0] write_data;
    reg [188:0] history [0:15];
    reg [15:0] present;
    reg [3:0] slot;
    reg [188:0] state;
    reg [159:0] coeff;
    reg signed [31:0] sample;
    reg load, issue;
    wire hit, overflow, ready;
    wire signed [31:0] y;
    wire signed [29:0] remainder;
    wire [127:0] past = state[127:0]; // y2, y1, x2, x1
    // Compute feedback when the section completes, leaving only a read
    // on the next issue. Preserve the same signed 31-bit wrap and clear
    // both residues on clipping. The last two sections use one residue.
    wire signed [30:0] previous = {state[157],state[157:128]};
    wire signed [30:0] current = {remainder[29],remainder};
    wire signed [30:0] updated = (MONO ? slot>=10 : slot[2]) ?
                                 current : (current <<< 1)-previous;
    wire signed [30:0] correction = state[188:158];
    wire [4:0] read_address = {bank,MONO ? slot : {1'b0,slot[2:0]}};
    dot_with_error #(5,1) core(clk,rst,issue,ready,{past,sample},coeff,
                               hit,y,overflow,correction,remainder);
    always @(posedge clk) begin
        // A strip flush clears signal history only. A concurrent shadow
        // write still completes, including the last row before a flush.
        write_pending <= write_row;
        write_address <= row;
        write_data <= coefficients;
        if (write_pending) coeff_mem[write_address] <= write_data;
        if (hit) history[slot] <= {overflow ? 31'sd0 : updated,remainder,past[95:64],y,past[31:0],sample};
        if (rst) begin
            done <= 0;
            load <= 0;
            issue <= 0;
            present <= 0;
            clip <= 0;
            slot <= 0;
        end else begin
            done <= 0;
            load <= 0;
            issue <= load;
            if (start) begin
                slot <= 0;
                sample <= in_l;
                load <= 1;
                clip <= 0;
            end
            if (load) begin
                state <= present[slot] ? history[slot] : 0;
                // Preserve read-before-write for this cycle, forwarding
                // only the preceding cycle's write on a row collision.
                coeff <= write_pending && read_address==write_address ?
                         write_data : coeff_mem[read_address];
            end
            if (hit) begin
                present[slot] <= 1;
                clip <= clip | overflow;
                load <= 1;
                sample <= y;
                slot <= slot+1'b1;
                if (MONO) begin
                    if (slot==10) out_l <= y;
                    if (slot==11) begin
                        key_l <= y;
                        out_r <= 0;
                        key_r <= 0;
                        load <= 0;
                        done <= 1;
                    end
                end else case(slot)
                    5: out_l <= y;
                    6: begin
                        key_l <= y;
                        slot <= 8;
                        sample <= in_r;
                    end
                    13: out_r <= y;
                    14: begin
                        key_r <= y;
                        load <= 0;
                        done <= 1;
                    end
                endcase
            end
        end
    end
endmodule
