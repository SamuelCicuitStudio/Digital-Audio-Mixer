// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Each port advertises ordered IDs nearest first. Forward on every poll.
// On a changed advertisement, withdraw ready and inspect one ID per core
// edge. This bounds the election path independently of the number of hops.
module line_map (
    input wire clk,rst,poll,
    input wire [15:0] uid, preferred,
    input wire [2:0] count_a,count_b,
    input wire [95:0] path_a,path_b,
    output reg [2:0] send_a,send_b,
    output reg [95:0] to_a,to_b,
    output reg [2:0] position,units,
    output reg [15:0] elected,
    output reg ready,changed,fault
);
    wire [3:0] length={1'b0,count_a}+count_b+1'b1;
    reg [95:0] old_a,old_b,left,right,seen;
    reg [15:0] old_uid,preferred_id,leader;
    reg [2:0] old_left,old_right,remaining_a,remaining_b;
    reg [1:0] stable;
    reg scanning,initialized;
`ifdef BETTY_CONTROL_PROOF
    always @* assert(!scanning || !ready);
`endif
    wire altered=!initialized || path_a!=old_a || path_b!=old_b ||
                 uid!=old_uid || preferred!=preferred_id ||
                 count_a!=old_left || count_b!=old_right;
    wire [15:0] candidate=remaining_a!=0 ? left[15:0] : right[15:0];
    wire [5:0] duplicate;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: check
        assign duplicate[i]=candidate==seen[16*i+:16];
    end endgenerate
    always @(posedge clk) begin
        if(rst) begin
            send_a<=0; send_b<=0; to_a<=0; to_b<=0;
            position<=0; units<=0; elected<=0;
            ready<=0; changed<=0; fault<=0; stable<=0;
            initialized<=0; scanning<=0;
        end else begin
            changed<=poll && altered;
            if(poll) begin
                send_a<=count_b>=6 ? 3'd7 : count_b+1'b1;
                send_b<=count_a>=6 ? 3'd7 : count_a+1'b1;
                to_a<={path_b[79:0],uid};
                to_b<={path_a[79:0],uid};
                if(stable!=3) stable<=stable+1'b1;
            end
            if(poll && altered) begin
                initialized<=1;
                stable<=0; ready<=0;
                position<=count_a; units<=length[2:0];
                old_a<=path_a; old_b<=path_b;
                old_left<=count_a; old_right<=count_b;
                old_uid<=uid; preferred_id<=preferred;
                remaining_a<=count_a; remaining_b<=count_b;
                left<=path_a; right<=path_b;
                seen<={80'd0,uid}; leader<=uid;
                fault<=uid==0 || length>6;
                scanning<=uid!=0 && length<=6;
            end else if(scanning) begin
                if(remaining_a==0 && remaining_b==0) begin
                    elected<=leader;
                    scanning<=0;
                end else begin
                    if(!candidate || |duplicate) fault<=1;
                    if(candidate==preferred_id || (leader!=preferred_id && candidate<leader))
                        leader<=candidate;
                    seen<={seen[79:0],candidate};
                    if(remaining_a!=0) begin
                        left<=left>>16;
                        remaining_a<=remaining_a-1'b1;
                    end else begin
                        right<=right>>16;
                        remaining_b<=remaining_b-1'b1;
                    end
                end
            end else if(initialized && !fault && stable==3) ready<=1;
        end
    end
endmodule
