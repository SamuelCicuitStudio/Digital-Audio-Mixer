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
    output reg [4:0] faults,
    output wire [159:0] counts
`ifdef BETTY_LIVE
    ,input wire hard_reset
`endif
);
    localparam W=SLOTS*LANES*24;
    wire boundary,complete,framing,breset,creset;
    wire [W-1:0] captured,queued,received;
    wire full_in,empty_in,full_out,empty_out;
    wire lost_in,starved_in,lost_out,starved_out;
    wire [3:0] level_a,level_b;
`ifdef BETTY_LIVE
    wire allow=attached && (!USB || !linked || master);
`else
    wire allow=!USB || (attached && (!linked || master));
`endif
    reg [1:0] missed;
    reg discard;
    wire flush=rst || !allow || discard;
    // Assert even when BCLK is stopped. Register release before the shared
    // two-stage synchronizers so no decoder feeds a remote preset directly.
    reg clear;
`ifdef BETTY_LIVE
    // External assertion survives a stopped clock. Clocked policy changes
    // must never feed a remote asynchronous reset through a LUT.
    always @(posedge clk or posedge hard_reset)
        if(hard_reset) clear<=1;
        else clear<=flush;
`else
    always @(posedge clk or posedge flush)
        if(flush) clear<=1;
        else clear<=0;
`endif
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
`ifdef BETTY_LIVE
    // Read a stable FIFO head only after the Gray pointer handshake.
    // Empty and the read address change on rising BCLK. Capture in this
    // domain on the intervening falling edge before the next boundary.
    reg [W-1:0] local_tx;
    always @(negedge bclk)
        if(!empty_out) local_tx<=queued;
    wire [W-1:0] serial_word=empty_out ? {W{1'b0}} : local_tx;
`else
    wire [W-1:0] serial_word=queued;
`endif
    serial_audio #(SLOTS,LANES,I2S,INVERT,RX_DELAY) serial(bclk,breset,fs,sd_in,sd_out,
        serial_word,captured,boundary,complete,framing);
    frame_fifo #(W,3,1) to_core(bclk,clk,{breset,creset},complete,tick && enabled,captured,received,
        full_in,empty_in,lost_in,starved_in,level_a,playback_level);
    frame_fifo #(W,3,1) to_peer(clk,bclk,{creset,breset},tx_we && enabled,boundary,tx,queued,
        full_out,empty_out,lost_out,starved_out,capture_level,level_b);

    // One toggle per failed serial transaction. The core clocks at 125 MHz
    // and each BCLK is <= 50 MHz. Independent event channels must never
    // be treated as a single synchronous word. Only global reset clears them.
    wire count_reset;
`ifdef BETTY_LIVE
    reset_release count_sync(bclk,hard_reset,count_reset);
`else
    reset_release count_sync(bclk,rst,count_reset);
`endif
    reg [2:0] change;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [2:0] toggle1,toggle2;
    reg [2:0] seen;
    always @(posedge bclk or posedge count_reset)
        if(count_reset) change<=0;
        else if(!breset)
            change<=change ^ {framing,complete && full_in,boundary && empty_out};
    always @(posedge clk) begin
        if(rst) begin
            toggle1<=0; toggle2<=0; seen<=0;
        end else begin
            toggle1<=change; toggle2<=toggle1; seen<=toggle2;
        end
    end
    wire [4:0] increment={toggle2 ^ seen,enabled && tx_we && full_out,
                          enabled && tick && empty_in};
    genvar c;
    generate for(c=0;c<5;c=c+1) begin: cumulative
        reg [31:0] total;
        always @(posedge clk)
            if(rst) total<=0;
            else if(increment[c] && !(&total)) total<=total+1'b1;
        assign counts[32*c+:32]=total;
    end endgenerate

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
