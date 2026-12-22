// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Custom synchronous GPIF II master in FX3. Each accepted strobe transfers
// one halfword. Separate pointers allow pauses and alternating directions.
// One idle PCLK before and after changing read direction. FX3 drives only
// during writes. 12 little-endian signed PCM slots, valid in bits 31:8.
// Capture low bytes hold link-local timing data stripped before USB.
module fx3_pcm(
    input wire clk, reset, tick, grant,
    input wire [287:0] capture,
    input wire [47:0] main_pair,
    output reg [287:0] playback,
    output reg valid,
    input wire pclk, online, read_bus, strobe,
    output wire ready,
    inout wire [15:0] dq,
    output wire enabled,
    output wire [5:0] level,
    output reg lost
);
    wire clear=reset || !grant || !online;
    wire cr,pr;
    reset_release cs(clk,clear,cr);
    // Cascade the registered clear across domains. Revocation still asserts
    // asynchronously, even with either clock stopped. Only the core reset
    // flop drives the PCLK reset synchronizer, never the grant decoder.
    reset_release ps(pclk,cr,pr);
    assign enabled=!cr;
    wire cap_empty,cap_full,play_empty,play_full;
    wire [287:0] cap_head,play_head;
    reg [31:0] frame_id;
    wire [39:0] timing;
    // Count source samples, including failed FIFO pushes. A dropped
    // capture must appear as a gap, never as a slower audio clock.
    always @(posedge clk or posedge cr)
        if(cr) frame_id<=0;
        else if(tick) frame_id<=frame_id+1'b1;
    wire [47:0] main_head;
    wire [95:0] metadata={main_head,8'hb3,timing};
    reg [4:0] rd,wr;
    reg [367:0] partial;
    wire [383:0] incoming={dq,partial};
    wire [383:0] outgoing;
    wire [287:0] packed_in;
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: slot
        assign outgoing[32*i+:32]={cap_head[24*i+:24],metadata[8*i+:8]};
        assign packed_in[24*i+:24]=incoming[32*i+8+:24];
    end endgenerate
    // Snapshot the FIFO head on PCLK before exposing any word to GPIF.
    // Pop only on the last accepted word. The captured slot therefore still
    // counts toward FIFO capacity. READY inserts one refill cycle per frame.
    reg reading, staged;
    reg [383:0] shift;
    always @(posedge pclk or posedge pr)
        if(pr) reading<=0;
        else reading<=read_bus;
    assign ready=!pr && (reading ? staged : !play_full);
    assign dq=(reading && ready) ? shift[15:0] : 16'bz;
    wire send=ready && strobe && reading && read_bus;
    always @(posedge pclk or posedge pr)
        if(pr) staged<=0;
        else if(!staged) staged<=!cap_empty;
        else if(send && rd==23) staged<=0;
    always @(posedge pclk)
        if(!staged && !cap_empty) shift<=outgoing;
        else if(send) shift<={16'b0,shift[383:16]};
    wire receive=ready && strobe && !reading && !read_bus;
    always @(posedge pclk or posedge pr)
        if(pr) begin rd<=0; wr<=0; end
        else begin
            if(send) rd<=rd==23 ? 0 : rd+1'b1;
            if(receive) wr<=wr==23 ? 0 : wr+1'b1;
        end
    always @(posedge pclk)
        if(receive && wr!=23) partial[wr*16+:16]<=dq;
    frame_fifo #(376,5,1) to_fx3(
        .wclk(clk),.rclk(pclk),.clear({cr,pr}),.push(tick),.pop(send && rd==23),
        .din({main_pair,lost,1'b0,level,frame_id,capture}),.head({main_head,timing,cap_head}),
        .empty(cap_empty),.full(cap_full));
    frame_fifo #(288,5,1) from_fx3(
        .wclk(pclk),.rclk(clk),.clear({pr,cr}),.push(receive && wr==23),
        .pop(tick && !play_empty),.din(packed_in),.head(play_head),
        .empty(play_empty),.full(play_full),.used_r(level));
    always @(posedge clk or posedge cr)
        if(cr) begin valid<=0; playback<=0; lost<=0; end
        else begin
            valid<=tick && !play_empty;
            if(tick) begin
                playback<=play_empty ? 0 : play_head;
                if(cap_full) lost<=1;
            end
        end
endmodule
