// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Validated management records arrive separately from the audio stream.
// Stage (4) is idempotent, activate (7) requires a matching staged map.
// Loss of topology or epoch invalidates the lease. Status (6) reads active.
module map_lease (
    input wire clk,rst,stable,tick,request,
    input wire [2:0] kind,
    input wire [31:0] epoch,command_epoch,
    input wire [15:0] requested,
    input wire [63:0] now,apply_at,
    output reg [15:0] active,
    output reg ack,reject,applied,staged,armed
);
    reg [31:0] lease;
    reg [63:0] target;
    wire match=staged && requested==active+16'd1 && target==apply_at;
    always @(posedge clk) begin
        ack<=0; reject<=0; applied<=0;
        if(rst || !stable || lease!=epoch) begin
            lease<=epoch; active<=0; staged<=0; armed<=0;
        end else if(tick && staged && now>=target) begin
            staged<=0; armed<=0;
            if(armed && now==target) begin
                active<=active+1'b1;
                applied<=1;
            end else reject<=1;
        end else if(request) begin
            if(command_epoch!=epoch) reject<=1;
            else if(kind==6) ack<=1;
            // Zero means no session or no active map. At generation FFFF
            // retain the current map until the supervisor renews the epoch.
            else if(epoch==0 || requested==0 ||
                    apply_at<=now || requested!=active+16'd1) reject<=1;
            else if(kind==4 && (!staged || match)) begin
                target<=apply_at; staged<=1; ack<=1;
            end else if(kind==7 && match) begin
                armed<=1; ack<=1;
            end else reject<=1;
        end
    end
endmodule
