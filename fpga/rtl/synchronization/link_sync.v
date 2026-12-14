// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// External reference-control interface. Sync stamps are compensated for
// two-way propagation before entry. trim is a bounded signed command.
// A new lease requires a fresh epoch and a common future start sample.
module link_sync (
    input wire clk,rst,stable,arm,tick,heartbeat,
    input wire [31:0] epoch,
    input wire [63:0] start_sample, now,
    input wire signed [15:0] error_ticks,
    output reg running, holdover,
    output reg signed [9:0] trim,
    output reg [31:0] losses
);
    reg [31:0] lease;
    reg [63:0] target;
    reg acquired;
    reg [1:0] good, missed;
    wire lock_ok=error_ticks>=-16'sd2 && error_ticks<=16'sd2;
    wire escaped=error_ticks>16'sd8 || error_ticks< -16'sd8;
    always @(posedge clk) begin
        if(rst) begin
            lease<=0; target<=0; running<=0; acquired<=0;
            good<=0; missed<=0; holdover<=0; trim<=0; losses<=0;
        end else if(!stable || (acquired && lease!=epoch)) begin
            if(running) losses<=losses+1'b1;
            acquired<=0; running<=0; holdover<=0; trim<=0;
        end else if(arm && !acquired && epoch!=lease && start_sample>now) begin
            lease<=epoch; target<=start_sample; acquired<=1;
            good<=0; missed<=0; trim<=0;
        end else if(tick && acquired) begin
            if(heartbeat) begin
                missed<=0; holdover<=0;
                if(lock_ok && good!=3) good<=good+1'b1;
                if(!lock_ok) good<=0;
                if(error_ticks>0 && trim> -10'sd250) trim<=trim-1'b1;
                if(error_ticks<0 && trim<10'sd250) trim<=trim+1'b1;
            end else begin
                missed<=missed+1'b1;
                good<=0;
                holdover<=running;
            end
            if(!running && now==target && good==3 && heartbeat && lock_ok)
                running<=1;
            if((running && ((heartbeat && escaped) || (!heartbeat && missed==2))) ||
               (!running && now>=target && !(now==target && good==3 && heartbeat && lock_ok))) begin
                running<=0; acquired<=0; holdover<=0;
                trim<=0; losses<=losses+1'b1;
            end
        end
    end
endmodule
