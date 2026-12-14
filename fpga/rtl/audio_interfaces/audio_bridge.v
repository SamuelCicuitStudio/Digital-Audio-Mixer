// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// A converter port runs with USB=0. For USB, the external controller
// exchanges only local PCM. Changing roles or detaching flushes both queues.
module audio_bridge #(parameter SLOTS=8, LANES=2, I2S=0, INVERT=0, RX_DELAY=1, USB=0) (
    input wire clk, rst, bclk, fs, attached, linked, master,
    input wire [LANES-1:0] sd_in,
    output wire [LANES-1:0] sd_out,
    input wire tick, tx_we,
    input wire [SLOTS*LANES*24-1:0] tx,
    output reg [SLOTS*LANES*24-1:0] rx,
    output reg valid,
    output wire enabled,
    output wire [3:0] playback_level, capture_level,
    output reg [31:0] sample_count, last_frame_time,
    output reg [4:0] faults
);
    localparam W=SLOTS*LANES*24;
    wire boundary,complete,framing,breset,creset;
    wire [W-1:0] captured,queued,received;
    wire full_in,empty_in,full_out,empty_out;
    wire lost_in,starved_in,lost_out,starved_out;
    wire [3:0] level_a,level_b;
    wire allow=!USB || (attached && (!linked || master));
    reg [1:0] missed;
    reg discard;
    wire clear=rst || !allow || discard;
    wire [LANES-1:0] serial_out;
    assign sd_out=breset ? 0 : serial_out;
    // A stopped serial clock cannot empty a queue. Flush both ends on the
    // third consecutive miss, then allow the receiver to acquire again.
    always @(posedge clk) begin
        if(rst || !allow || discard) begin
            missed<=0;
            discard<=0;
        end else if(tick && enabled) begin
            missed<=empty_in ? missed+1'b1 : 0;
            discard<=empty_in && missed==2;
        end
    end
    reset_release bsync(bclk,clear,breset);
    reset_release csync(clk,clear,creset);
    assign enabled=!creset && allow;
    serial_audio #(SLOTS,LANES,I2S,INVERT,RX_DELAY) serial(bclk,breset,fs,sd_in,serial_out,
        queued,captured,boundary,complete,framing);
    frame_fifo #(W) to_core(bclk,clk,clear,complete,tick && enabled,captured,received,
        full_in,empty_in,lost_in,starved_in,level_a,playback_level);
    frame_fifo #(W) to_peer(clk,bclk,clear,tx_we && enabled,boundary,tx,queued,
        full_out,empty_out,lost_out,starved_out,capture_level,level_b);

    // Synchronize sticky event levels. Local counters keep running even if
    // a disconnected peer stops BCLK entirely.
    reg [2:0] events;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [2:0] e1,e2;
    reg [31:0] timestamp;
    always @(posedge bclk or posedge breset)
        if(breset) events<=0;
        else events<=events | {framing,lost_in,starved_out};
    always @(posedge clk) begin
        if(rst) begin
            timestamp<=0; sample_count<=0; last_frame_time<=0;
        end else begin
            timestamp<=timestamp+1'b1;
            if(tick) begin
                sample_count<=sample_count+1'b1;
                last_frame_time<=timestamp;
            end
        end
        if(creset) begin
            e1<=0; e2<=0;
            if(rst || !allow) faults<=0;
            rx<=0; valid<=0;
        end else begin
            e1<=events; e2<=e1;
            faults<=faults | {e2,lost_out,starved_in};
            valid<=tick && !empty_in;
            if(tick) rx<=received;
        end
    end
endmodule
