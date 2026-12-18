// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// In-band BT v1 kind 8. One 16-byte body and four CRC bytes per direction.
// The guard interval separates this message from the audio codec.
module gateway_advert (
    input wire clk,rst,tick,send,window,
    input wire [31:0] epoch,frame,
    input wire [15:0] generation,
    input wire [5:0] requests,grant,
    input wire [10:0] incoming,
    output wire [10:0] outgoing,
    output reg [5:0] seen,lease,
    output reg invalid,
    output wire complete
);
    reg [127:0] tx,rx;
    reg [31:0] tx_crc,rx_crc;
    reg [23:0] suffix;
    reg [4:0] pos,index;
    reg sending,receiving,check,accepted,crc_ok;
    assign complete=accepted && !invalid;
    wire [7:0] value=pos<16 ? tx[127:120] : ~tx_crc[31:24];
    wire [31:0] next_tx,next_rx;
    wire [7:0] data=incoming[7:0];
    wire first=incoming[9];
    wire last=incoming[8];
    wire valid=window && incoming[10];
    wire header_ok=rx[127:16]=={32'h42540108,epoch,frame,generation};
    wire [5:0] offered=rx[5:0];
    wire grant_ok=(offered & (offered-1'b1))==0;
    crc32_byte fold_tx(tx_crc,value,next_tx);
    crc32_byte fold_rx(first ? 32'hffffffff : rx_crc,data,next_rx);
    assign outgoing={sending,sending && pos==0,sending && pos==19,value};
    always @(posedge clk) begin
        if(rst || tick) begin
            sending<=0; pos<=0;
            receiving<=0; index<=0; check<=0; accepted<=0;
            seen<=0; lease<=0; invalid<=0;
        end else begin
            if(send) begin
                tx<={32'h42540108,epoch,frame,generation,4'b0,requests,grant};
                pos<=0; tx_crc<=32'hffffffff; sending<=1;
            end else if(sending) begin
                tx<=tx<<8;
                tx_crc<=pos<16 ? next_tx : tx_crc<<8;
                pos<=pos+1'b1;
                if(pos==19) sending<=0;
            end
            check<=0;
            if(check) begin
                if(crc_ok && header_ok && grant_ok && rx[15:12]==0) begin
                    accepted<=1;
                    seen<=rx[11:6];
                    lease<=offered;
                end else invalid<=1;
            end else if(valid && !accepted) begin
                if(first && !last) begin
                    rx<={120'd0,data}; rx_crc<=next_rx;
                    receiving<=1; index<=1;
                end else if(!receiving || last!=(index==19)) begin
                    invalid<=1; receiving<=0;
                end else begin
                    index<=index+1'b1;
                    if(index<16) begin
                        rx<={rx[119:0],data}; rx_crc<=next_rx;
                    end else suffix<={suffix[15:0],data};
                    if(last) begin
                        receiving<=0; check<=1;
                        crc_ok<={suffix,data}==~rx_crc;
                    end
                end
            end else if(receiving) begin
                invalid<=1; receiving<=0;
            end
        end
    end
endmodule

// Each logical block has a unique slot in the validated map. The stable
// timing leader arbitrates, even when the PC moves to another unit.
// Expire grants each round. Wait seven rounds after withdrawal, longer
// than any stale grant can travel on a six-box line.
module gateway #(parameter EXTERNAL_CLEAR=0) (
    input wire clk,rst,tick,coordinator,link_up,session,
    input wire has_a,has_b,
    input wire [2:0] slot_id,
    input wire [31:0] epoch,frame,
    input wire [15:0] generation,
    input wire [21:0] ingress,
    output wire [21:0] outgoing,
    output reg window,
    output wire owner,
    output reg [5:0] selected,
    output reg [31:0] errors
);
    reg [9:0] phase;
    reg [2:0] quiet;
    reg [5:0] to_a,to_b,forward_a,forward_b;
    reg remote,allow_idle,report_a,report_b;
    wire [5:0] local_mask=6'b000001<<slot_id;
    wire eligible=link_up && session;
    wire [5:0] request=eligible ? local_mask : 0;
    wire [5:0] seen_a,seen_b,grant_a,grant_b;
    // Silence is not a negative response. A valid request bitmap covers
    // the entire branch behind its transmitter. A terminus supplies the
    // empty branch, relays withhold the next report after a lost round.
    wire good_a,good_b;
    wire complete_a=!has_a || good_a;
    wire complete_b=!has_b || good_b;
    wire [5:0] votes_a=has_a && good_a ? seen_a : 6'd0;
    wire [5:0] votes_b=has_b && good_b ? seen_b : 6'd0;
    wire [5:0] all_requests=votes_a | votes_b | request;
    wire [5:0] choice=all_requests & (~all_requests+6'd1);
    wire [5:0] valid_a=has_a && good_a ? grant_a : 6'd0;
    wire [5:0] valid_b=has_b && good_b ? grant_b : 6'd0;
    wire [5:0] received=valid_a | valid_b;
    // Reserve propagation time for both records. At 192 kHz the
    // shortest period is 651 clocks. The final 11 clocks stay idle.
    localparam [9:0] OPEN=10'd464, ADVERTISE=10'd472, CLOSE=10'd640;
    wire send=phase==ADVERTISE;
    wire bad_a,bad_b;
    // Decode next cycle's window in parallel with the phase counter.
    // Both reset and the tick reload a phase outside the window.
    always @(posedge clk) begin
        if(rst || tick) window<=0;
        else window<=(phase>=OPEN-1'b1 && phase<CLOSE-1'b1);
    end
`ifdef BETTY_CONTROL_PROOF
    always @* assert(window==(phase>=OPEN && phase<CLOSE));
`endif
    // Idle leader USB needs a complete, empty scan. Live service still
    // requires a grant and an eligible local session.
    // The system wrapper applies the same clear at the public owner port.
    // Standalone users retain the reset-qualified output.
    assign owner=(EXTERNAL_CLEAR || !rst) && (coordinator ?
        (selected==0 ? allow_idle && quiet==0 && !eligible : eligible && selected==local_mask) :
        (remote && eligible));
    gateway_advert a(clk,rst,tick,send && report_a,window,epoch,frame,generation,to_a,
        coordinator ? selected : forward_a,ingress[10:0],outgoing[10:0],seen_a,grant_a,bad_a,good_a);
    gateway_advert b(clk,rst,tick,send && report_b,window,epoch,frame,generation,to_b,
        coordinator ? selected : forward_b,ingress[21:11],outgoing[21:11],seen_b,grant_b,bad_b,good_b);
    always @(posedge clk) begin
        if(rst) begin
            phase<=1023; selected<=0; quiet<=0;
            to_a<=0; to_b<=0; forward_a<=0; forward_b<=0;
            errors<=0; remote<=0; allow_idle<=0; report_a<=0; report_b<=0;
        end else if(tick) begin
            phase<=1;
            report_a<=complete_b;
            report_b<=complete_a;
            allow_idle<=complete_a && complete_b && all_requests==0;
            to_a<=request | votes_b;
            to_b<=request | votes_a;
            forward_a<=valid_b;
            forward_b<=valid_a;
            remote<=received==local_mask && local_mask!=0;
            if(bad_a || bad_b) errors<=errors+1'b1;
            if(!coordinator) begin
                selected<=received; quiet<=0;
            end else if(selected!=0) begin
                if(!(selected & all_requests)) begin
                    selected<=0; quiet<=7;
                end
            end else if(quiet!=0) quiet<=quiet-1'b1;
            else selected<=choice;
        end else if(phase!=1023) phase<=phase+1'b1;
    end
endmodule
