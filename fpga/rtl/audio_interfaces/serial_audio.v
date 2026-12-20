// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// PCM24 in 32 bits, MSB first. A TDM pulse or an I2S left boundary
// precedes transmit MSB by one bit clock. RX_DELAY=2 retimes the
// one-bit-offset TDM input on the following falling edge. Account for
// the extra bit by dropping one trailing pad bit per lane.
// Channel index = lane*SLOTS+slot. Least significant word is channel 0.
module serial_audio #(parameter SLOTS=8, LANES=2, I2S=0, INVERT=0, RX_DELAY=1) (
    input wire bclk, reset, fs,
    input wire [LANES-1:0] sd_in,
    output reg [LANES-1:0] sd_out,
    input wire [24*SLOTS*LANES-1:0] tx,
    output wire [24*SLOTS*LANES-1:0] rx,
    output wire boundary, complete, framing_error
);
    localparam BITS=32*SLOTS;
    reg previous, synced, bad_ws;
    reg [8:0] position;
    reg [BITS*LANES-1:0] receive, transmit;
    wire [BITS*LANES-1:0] serial_tx, captured, shifted_tx, shifted_rx;
    wire [LANES-1:0] next_bit;
    wire polarity=fs^INVERT;
    assign boundary=!reset && (I2S ? previous && !polarity : polarity);
    wire length_ok=position==BITS-1;
    assign complete=boundary && synced && length_ok && !bad_ws;
    assign framing_error=!reset && synced && ((boundary && (!length_ok || bad_ws)) ||
                                               (!boundary && length_ok));
    wire [LANES-1:0] bits;
    generate if(RX_DELAY==2) begin: translated
        (* IOB="TRUE" *) reg [LANES-1:0] held;
        always @(negedge bclk) held<=sd_in;
        assign bits=held;
    end else begin: direct
        assign bits=sd_in;
    end endgenerate
    genvar l,s;
    generate
        for(l=0;l<LANES;l=l+1) begin: lane
            assign shifted_rx[BITS*l+:BITS]={receive[BITS*l+:BITS-1],bits[l]};
            assign shifted_tx[BITS*l+:BITS]={transmit[BITS*l+:BITS-1],1'b0};
            assign next_bit[l]=transmit[BITS*(l+1)-1];
            for(s=0;s<SLOTS;s=s+1) begin: slot
                assign serial_tx[BITS*(l+1)-32*(s+1)+:32]={tx[24*(l*SLOTS+s)+:24],8'b0};
                assign rx[24*(l*SLOTS+s)+:24]=captured[BITS*(l+1)-32*(s+1)+8-(RX_DELAY==2)+:24];
            end
        end
    endgenerate
    assign captured=RX_DELAY ? shifted_rx : receive;
    always @(posedge bclk) begin
        receive<=shifted_rx;
        if(reset) begin
            previous<=0;
            synced<=0;
            position<=0;
            bad_ws<=0;
            transmit<=0;
        end else begin
            previous<=polarity;
            if(boundary) begin
                synced<=1;
                position<=0;
                bad_ws<=0;
                transmit<=serial_tx;
            end else begin
                transmit<=shifted_tx;
                if(synced) begin
                    if(length_ok) synced<=0;
                    else position<=position+1'b1;
                    if(I2S && (polarity!=(position>=31))) bad_ws<=1;
                end
            end
        end
    end
    // A dedicated output register can clear immediately on a stalled
    // clock without a combinational gate between the register and pin.
    always @(negedge bclk or posedge reset)
        if(reset) sd_out<=0;
        else sd_out<=next_bit;
endmodule
