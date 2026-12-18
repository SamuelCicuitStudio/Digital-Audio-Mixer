// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module reset_release(input wire clk, clear, output wire reset);
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] chain;
    always @(posedge clk or posedge clear)
        if (clear) chain <= 3;
        else chain <= {chain[0],1'b0};
    assign reset=chain[1];
endmodule

// Dual-clock, first-word-visible frame buffer. AW >= 2. Both domains must
// receive the same flush. Only Gray pointers cross through synchronizers.
module frame_fifo #(parameter WIDTH=32, AW=3, SHARED_RESET=0) (
    input wire wclk, rclk,
    input wire [SHARED_RESET:0] clear,
    input wire push, pop,
    input wire [WIDTH-1:0] din,
    output wire [WIDTH-1:0] head,
    output reg full, empty, overflow, underflow,
    output wire [AW:0] used_w, used_r
);
    wire wrst,rrst;
    // A bridge releases each clock domain once for both queues and its
    // serializer. Standalone users supply the original asynchronous clear.
    generate if (SHARED_RESET) begin: shared
        assign {wrst,rrst}=clear;
    end else begin: local_reset
        reset_release sw(wclk,clear,wrst);
        reset_release sr(rclk,clear,rrst);
    end endgenerate
    reg [WIDTH-1:0] storage [0:(1<<AW)-1];
    reg [AW:0] wp,rp,wgray,rgray;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [AW:0] w1,w2,r1,r2;
    wire [AW:0] next_w=wp+(push && !full);
    wire [AW:0] next_r=rp+(pop && !empty);
    wire [AW:0] gray_w=next_w^(next_w>>1);
    wire [AW:0] gray_r=next_r^(next_r>>1);
    function [AW:0] binary;
        input [AW:0] value;
        integer i;
        begin
            binary[AW]=value[AW];
            for (i=AW-1;i>=0;i=i-1) binary[i]=binary[i+1]^value[i];
        end
    endfunction
    assign used_w=wp-binary(r2);
    assign used_r=binary(w2)-rp;
    assign head=empty ? 0 : storage[rp[AW-1:0]];
    always @(posedge wclk)
        if (!wrst && push && !full) storage[wp[AW-1:0]] <= din;
    always @(posedge wclk or posedge wrst) begin
        if (wrst) begin
            wp<=0; wgray<=0; r1<=0; r2<=0; full<=0; overflow<=0;
        end else begin
            r1<=rgray; r2<=r1;
            wp<=next_w; wgray<=gray_w;
            full<=gray_w=={~r2[AW:AW-1],r2[AW-2:0]};
            overflow<=push && full;
        end
    end
    always @(posedge rclk or posedge rrst) begin
        if (rrst) begin
            rp<=0; rgray<=0; w1<=0; w2<=0; empty<=1; underflow<=0;
        end else begin
            w1<=wgray; w2<=w1;
            rp<=next_r; rgray<=gray_r;
            empty<=gray_r==w2;
            underflow<=pop && empty;
        end
    end
endmodule
