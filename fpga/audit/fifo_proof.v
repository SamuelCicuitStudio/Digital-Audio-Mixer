// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Yosys exposes internal wires after elaborating the original FIFO.
// The observation clock samples the state before each optional pair of edges.
module fifo_proof #(parameter WIDTH=1) (
    input wire observe, wclk, rclk, clear, push, pop,
    input wire [WIDTH-1:0] din,
    output wire invariant, step, reset_ok, no_wrap, no_full
);
    wire [WIDTH-1:0] head, m0,m1,m2,m3,m4,m5,m6,m7;
    wire [3:0] wp, rp, wgray, rgray, w1,w2,r1,r2,used_w,used_r;
    wire [1:0] sw, sr;
    wire full, empty, overflow, underflow;
    frame_fifo dut(
        .wclk(wclk), .rclk(rclk), .clear(clear), .push(push), .pop(pop),
        .din(din), .head(head), .full(full), .empty(empty),
        .overflow(overflow), .underflow(underflow), .used_w(used_w), .used_r(used_r),
        .wp(wp), .rp(rp), .wgray(wgray), .rgray(rgray),
        .w1(w1), .w2(w2), .r1(r1), .r2(r2),
        .\local_reset.sw.chain (sw), .\local_reset.sr.chain (sr),
        .\storage[0] (m0), .\storage[1] (m1), .\storage[2] (m2), .\storage[3] (m3),
        .\storage[4] (m4), .\storage[5] (m5), .\storage[6] (m6), .\storage[7] (m7)
    );
    wire [8*WIDTH-1:0] mem={m7,m6,m5,m4,m3,m2,m1,m0};
    wire [WIDTH-1:0] front=rp[2:0]==0 ? m0 : rp[2:0]==1 ? m1 :
        rp[2:0]==2 ? m2 : rp[2:0]==3 ? m3 : rp[2:0]==4 ? m4 :
        rp[2:0]==5 ? m5 : rp[2:0]==6 ? m6 : m7;
    function [3:0] decode;
        input [3:0] gray;
        begin decode={gray[3],^gray[3:2],^gray[3:1],^gray}; end
    endfunction

    // All pointer differences are modulo sixteen, including a wrap at 15.
    wire [3:0] fill=wp-rp;
    wire [3:0] write_lag=wp-decode(w1), older_write_lag=wp-decode(w2);
    wire [3:0] read_lag=rp-decode(r1), older_read_lag=rp-decode(r2);
    wire pointers=decode(wgray)==wp && decode(rgray)==rp &&
        fill<=8 && write_lag<=older_write_lag && older_write_lag<=fill &&
        read_lag<=older_read_lag && older_read_lag<=4'd8-fill;
    // Flags can stay asserted an extra edge after space or data becomes visible.
    wire conservative=used_r==fill-older_write_lag && used_w==fill+older_read_lag &&
        (full || used_w<8) && (empty || used_r>0);
    wire resets=sw!=1 && sr!=1 &&
        (!sw[1] || (wp==0 && rp==0 && w1==0 && w2==0 && r1==0 && r2==0 &&
                     empty && !full && !overflow)) &&
        (!sr[1] || (rp==0 && w1==0 && w2==0 && r1==0 && r2==0 && empty && !underflow));
    assign invariant=pointers && conservative && resets &&
        head==(empty ? {WIDTH{1'b0}} : front);
    assign reset_ok=invariant && sw==3 && sr==3;

    reg [3:0] old_w,old_r,old_fill;
    reg [8*WIDTH-1:0] old_mem;
    reg [WIDTH-1:0] old_data;
    reg offer, request, write_ok, read_ok, old_over, old_under, old_clear;
    reg [1:0] old_sw,old_sr;
    always @(posedge observe) begin
        old_clear<=clear;
        old_w<=wp; old_r<=rp; old_fill<=fill;
        old_mem<=mem; old_data<=din; old_sw<=sw; old_sr<=sr;
        offer<=push; request<=pop;
        write_ok<=!sw[1] && !full; read_ok<=!sr[1] && !empty;
        old_over<=overflow; old_under<=underflow;
    end
    wire put=wclk && offer && write_ok;
    wire take=rclk && request && read_ok;
    wire [7:0] writes;
    genvar i;
    generate for (i=0;i<8;i=i+1) begin: expected
        assign writes[i]=mem[i*WIDTH+:WIDTH]==
            ((put && old_w[2:0]==i) ? old_data : old_mem[i*WIDTH+:WIDTH]);
    end endgenerate
    wire advance=wp==old_w+put && rp==old_r+take &&
        (!put || old_fill<8) && (!take || old_fill>0) &&
        &writes;
    wire release_ok=sw==(wclk ? {old_sw[0],1'b0} : old_sw) &&
        sr==(rclk ? {old_sr[0],1'b0} : old_sr);
    wire flags=overflow==(wclk ? (!old_sw[1] && offer && !write_ok) : old_over) &&
        underflow==(rclk ? (!old_sr[1] && request && !read_ok) : old_under);
    // clk2fflogic holds the asynchronous reset on a coincident deassertion.
    assign step=(clear || old_clear) ? reset_ok : invariant && advance && release_ok && flags;
    assign no_wrap=!(put && take && old_w==15 && wp==0);
    assign no_full=!(full && overflow && fill==8);
endmodule
