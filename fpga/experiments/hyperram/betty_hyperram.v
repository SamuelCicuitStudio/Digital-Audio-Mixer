// SPDX-License-Identifier: MIT
// S27KS0642 word engine. One step = one full memory clock in the PHY.
// Upper byte on the rising edge. The PHY owns delay, DDR cells, reset
// timing, read capture and recovery of its pipelines on abort.
module betty_hyperram #(
    parameter integer LATENCY = 7,  // CR0[7:4] decoded, 3..7
    parameter integer FIXED = 1,    // power-up is twice LATENCY
    parameter integer READ_WINDOW = 8,
    parameter integer RECOVERY = 8
)(
    input wire clk, input wire rst, input wire phy_ready,
    input wire request, output wire ready, input wire write,
    input wire id_read, input wire [21:0] word_address,
    input wire [15:0] data, input wire [1:0] byte_en,
    output reg done, output reg error, output reg [15:0] result,
    output wire cs_n, output wire ck_run, output wire dq_enable,
    output wire [15:0] dq_out, output wire rwds_enable,
    output wire [1:0] rwds_out, input wire extra_latency,
    input wire read_valid, input wire [15:0] read_word
);
    localparam [3:0] IDLE=0, SELECT=1, CA0=2, CA1=3, CA2=4,
                     WAIT_DATA=5, RECEIVE=6, SEND=7, HOLD=8, GAP=9;
    reg [3:0] state;
    reg [47:0] ca;
    reg [15:0] payload;
    reg [1:0] mask;
    reg [7:0] count;
    wire enabled = !rst && phy_ready;
    assign ready = enabled && state==IDLE;
    assign cs_n = !enabled || state==IDLE || state==GAP;
    assign ck_run = !cs_n && state!=SELECT && state!=HOLD;
    assign dq_enable = ck_run && (state==CA0 || state==CA1 || state==CA2 || state==SEND);
    assign dq_out = state==CA0 ? ca[47:32] : state==CA1 ? ca[31:16] :
                    state==CA2 ? ca[15:0] : payload;
    assign rwds_enable = ck_run && (state==SEND ||
                           (state==WAIT_DATA && !ca[47] && count==1));
    assign rwds_out = state==SEND ? mask : 2'b00;

    always @(posedge clk) begin
        done <= 0;
        error <= 0;
        if (rst) begin
            state <= GAP;
            count <= RECOVERY;
            result <= 0;
            ca <= 0;
            payload <= 0;
            mask <= 3;
        end else if (!phy_ready) begin
            state <= GAP;
            count <= RECOVERY;
            done <= state!=IDLE && state!=GAP && state!=HOLD;
            error <= state!=IDLE && state!=GAP && state!=HOLD;
            result <= 0;
        end else case (state)
            IDLE: if (request) begin
                result <= 0;
                if (id_read && write) begin
                    done <= 1;
                    error <= 1;
                end else begin
                    // Linear memory or read-only ID0. No user register writes.
                    ca <= id_read ? 48'he00000000000 :
                        {!write,2'b01,10'd0,word_address[21:3],13'd0,word_address[2:0]};
                    payload <= data;
                    mask <= ~byte_en;
                    state <= SELECT;
                end
            end
            SELECT: state <= CA0;
            CA0: state <= CA1;
            CA1: state <= CA2;
            CA2: begin
                // Count from the first edge following CA1, including CA2.
                count <= ((FIXED!=0 || extra_latency) ? 2*LATENCY : LATENCY)-1;
                state <= WAIT_DATA;
            end
            WAIT_DATA: if (count>1) count <= count-1'b1;
                       else begin
                           state <= ca[47] ? RECEIVE : SEND;
                           count <= READ_WINDOW;
                       end
            RECEIVE: if (read_valid || count==1) begin
                         if (read_valid) result <= read_word;
                         error <= !read_valid;
                         done <= 1;
                         state <= HOLD;
                     end else count <= count-1'b1;
            SEND: begin
                state <= HOLD;
                done <= 1;
            end
            HOLD: begin
                count <= RECOVERY;
                state <= GAP;
            end
            GAP: if (count>1) count <= count-1'b1;
                 else state <= IDLE;
            default: state <= GAP;
        endcase
    end
endmodule
