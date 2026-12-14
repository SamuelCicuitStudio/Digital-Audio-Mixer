// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One shared squarer. Sample all tap points together on a completed frame.
// Each entry uses five clocks. The mixer never waits on this observer.
// Mean-square stays integer. Only the control processor needs a square root.
module meter_bank(
    input wire clk,rst,observe,
    input wire [31:0] tag,
    input wire [1199:0] taps,
    input wire [49:0] clip,
    input wire [7:0] index,
    output reg [31:0] value,
    output reg [31:0] published,missed,
    output reg ready
);
    reg [1199:0] queue;
    reg [49:0] flags;
    reg [5:0] lane,count;
    reg [2:0] phase;
    reg [31:0] active_tag;
    reg bank;
    reg [23:0] magnitude;
    reg [47:0] square;
    reg [78:0] stats [0:63]; // overload, peak, energy
    reg [78:0] prior,updated;
    reg [72:0] visible [0:127]; // overload, peak, mean square
    wire [23:0] x=queue[23:0];
    wire [23:0] peak=count==0 || magnitude>prior[77:54] ? magnitude : prior[77:54];
    wire [53:0] energy=(count==0 ? 54'd0 : prior[53:0])+{6'b0,square};
    wire overload=flags[0] || (count!=0 && prior[78]);
    wire [6:0] location={bank,index[5:0]};
    always @(posedge clk) begin
        if(!ready || index[5:0]>=50) value<=0;
        else case(index[7:6])
            0: value<={visible[location][72],7'd0,visible[location][71:48]};
            1: value<=visible[location][31:0];
            2: value<={16'd0,visible[location][47:32]};
            default: value<=0;
        endcase
        if(rst) begin
            phase<=0; count<=0; missed<=0; published<=0;
            ready<=0; bank<=0;
        end else if(observe) begin
            // A truncated scan invalidates its partial accumulation, never
            // the last fully published bank. Restart at sample 0.
            if(phase!=0) begin count<=0; missed<=missed+1'b1; end
            phase<=1; queue<=taps; flags<=clip; active_tag<=tag; lane<=0;
        end else case(phase)
            1: begin
                magnitude<=x[23] ? -x : x;
                prior<=stats[lane];
                phase<=2;
            end
            2: begin square<=magnitude*magnitude; phase<=3; end
            3: begin updated<={overload,peak,energy}; phase<=4; end
            4: begin
                stats[lane]<=updated;
                if(count==63) visible[{~bank,lane}]<=updated[78:6];
                phase<=5;
            end
            5: begin
                queue<=queue>>24; flags<=flags>>1;
                lane<=lane+1'b1;
                if(lane==49) begin
                    phase<=0; count<=count+1'b1;
                    if(count==63) begin
                        ready<=1; published<=active_tag; bank<=~bank;
                    end
                end else phase<=1;
            end
        endcase
    end
endmodule
