// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One-clock inductive step over the actual observable control interface.
// No restriction on concurrent writes, sample pulses or acknowledgement data.
module flex_proof(input wire clk,rst,tick,request,confirm,
    input wire [31:0] data, output wire invariant,step,negative,
    output wire fault,contained,escaped);
    wire [11:0] active,changed;
    wire [1:0] rate;
    wire linked,started;
    wire [5:0] level;
    wire [31:0] txn,summary;
    flex_guard dut(clk,rst,tick,request,confirm,data,active,rate,linked,started,
        changed,level,txn,summary);
    wire [2:0] state=txn[26:24];
    wire [11:0] target=txn[11:0];
    // All reachable profile shapes. In particular the two approvals
    // must be received in states where the gain for changed lanes is zero.
    wire idle=state==0 && level==32 && changed==0 && active==target;
    wire before_apply=state>=1 && state<=5 && changed!=0 &&
        changed==(active^target) &&
        (state==1 ? (level>0 && level<=32) : level==0);
    wire returning=state==6 && active==target && changed!=0 && level<32;
    assign invariant=rate!=3 && (idle || before_apply || returning) &&
        (started || (idle && txn[23:12]==0));
    reg [2:0] prev;
    reg [11:0] old_mask,old_changed;
    reg [23:0] old_id;
    reg [5:0] old_level;
    reg [2:0] profile;
    reg reset_q,tick_q,iso_q,ready_q,live_q;
    always @(posedge clk) begin
        reset_q<=rst; tick_q<=tick; prev<=state; old_mask<=active;
        old_level<=level; old_id<=txn[23:0]; old_changed<=changed;
        profile<={linked,rate}; live_q<=started || tick;
        iso_q<=!request && confirm && data=={8'h51,txn[23:0]};
        ready_q<=!request && confirm && data=={8'ha2,txn[23:0]};
    end
    wire start_safe=idle && !started && active==12'h03f &&
        txn[23:12]==0 && !linked && rate==1;
    wire locked=started && {linked,rate}==profile &&
        (active==old_mask || (prev==5 && tick_q && state==6 &&
        old_level==0 && level==0 && active==old_id[11:0]));
    wire same_transaction=prev==0 || (txn[23:0]==old_id &&
        (state==0 || changed==old_changed));
    wire edge_ok=
        (prev==0 && (state==0 || (state==1 && level==32 &&
            txn[23:12]==old_id[23:12]+1'b1))) ||
        (prev==1 && state==((tick_q && old_level==1) ? 2 : 1) &&
            level==old_level-tick_q) ||
        (prev==2 && state==(tick_q ? 3 : 2)) ||
        (prev==3 && state==(iso_q ? 4 : 3)) ||
        (prev==4 && state==(ready_q ? 5 : 4)) ||
        (prev==5 && state==(tick_q ? 6 : 5)) ||
        (prev==6 && state==((tick_q && old_level==31) ? 0 : 6) &&
            level==old_level+tick_q);
    assign step=invariant && (reset_q ? start_safe :
        (edge_ok && same_transaction && (!live_q || locked)));
    // Separate proof from an arbitrary illegal binary state. No constraints
    // on the rest of the registers or on requests, confirmations or ticks.
    assign fault=state==7 && !rst;
    assign contained=state==7 && active==old_mask && txn[23:0]==old_id &&
        {linked,rate}==profile && changed==4095 && level==0 && started;
    assign escaped=state!=7;
    // False claim must have a witness: state 3 never accepts isolation.
    assign negative=!(prev==3 && state==4 && !reset_q);
endmodule
