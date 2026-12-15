// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Experimental group Main. The controller must reset the candidate and
// both raw paths together on reconfiguration or loss of synchronization.
module main_node(
    input wire clk,rst,tick,permit,
    input wire [63:0] sample,
    input wire [31:0] epoch,
    input wire [15:0] generation,scene,
    input wire [2:0] units,position,owner,
    input wire wet_start,
    input wire [11:0] enabled,wet_valid,
    input wire [287:0] wet,
    input wire [215:0] pan_l,pan_r,
    input wire [10:0] from_a,from_b,raw_a,raw_b,
    input wire accept_a,accept_b,
    output wire [10:0] rx_a,rx_b,to_a,to_b,
    output wire valid,clipped,
    output wire signed [23:0] pcm_l,pcm_r
);
    reg [2:0] age;
    reg [63:0] expected;
    reg [72:0] saved;
    reg inhibited;
    wire [72:0] profile={epoch,generation,scene,units,position,owner};
    wire invalid=units==0 || units>6 || position>=units || owner>=units ||
                 (age!=0 && (profile!=saved || (tick && sample!=expected)));
    wire clear=rst || inhibited || !permit || invalid;
    always @(posedge clk) begin
        if(rst) inhibited<=0;
        else if(invalid || !permit) inhibited<=1;
        if(clear) age<=0;
        else if(tick) begin
            if(age!=7) age<=age+1'b1;
            expected<=sample+1'b1;
            saved<=profile;
        end
    end

    // Snapshot twelve independent mono strip outputs and signed Q3.15
    // gains. One multiply per side per clock, no intermediate quantization.
    reg [287:0] samples;
    reg [215:0] left,right;
    reg [11:0] mask;
    reg [3:0] count;
    reg seen,usable;
    reg signed [44:0] sum_l,sum_r;
    wire signed [23:0] x=mask[0] ? samples[23:0] : 24'd0;
    wire signed [41:0] l=x*$signed(left[17:0]);
    wire signed [41:0] r=x*$signed(right[17:0]);
    always @(posedge clk) begin
        if(clear || tick) begin
            count<=0; seen<=0; usable<=0;
        end else if(wet_start) begin
            samples<=wet; mask<=enabled; left<=pan_l; right<=pan_r;
            sum_l<=0; sum_r<=0; count<=12;
            seen<=1; usable<=!seen && (enabled & ~wet_valid)==0;
        end else if(count!=0) begin
            samples<=samples>>24; mask<=mask>>1;
            left<=left>>18; right<=right>>18;
            sum_l<=sum_l+$signed({{3{l[41]}},l});
            sum_r<=sum_r+$signed({{3{r[41]}},r});
            count<=count-1'b1;
        end
    end

    // At dispatch s, the newest finished Main contribution belongs to s-1.
    // The raw samples in the same packet still belong to s.
    reg [90:0] local_history [0:7];
    wire [90:0] newest={usable && count==0,sum_l,sum_r};
    wire [2:0] counter=sample[2:0];
    always @(posedge clk)
        if(tick && !clear) local_history[counter]<=newest;
    wire [2:0] reverse_rank=units-position-1'b1;
    wire [2:0] east_at=counter-position, west_at=counter-reverse_rank;
    wire [90:0] local_east=position==0 ? newest : local_history[east_at];
    wire [90:0] local_west=reverse_rank==0 ? newest : local_history[west_at];
    wire [540:0] east,west;
    main_hop #(0) e(clk,clear,tick,units,position,owner,age,scene,counter,
        local_east,from_a,raw_b,accept_a,rx_a,to_b,east);
    main_hop #(1) w(clk,clear,tick,units,position,owner,age,scene,counter,
        local_west,from_b,raw_a,accept_b,rx_b,to_a,west);

    // Each branch includes this unit. Choose exactly one copy of its pair.
    wire [539:0] merged;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: choose
        if(i==0) assign merged[539-:90]=east[539-:90];
        else assign merged[539-i*90-:90]=i<=position ? east[539-i*90-:90] :
                                                 west[539-i*90-:90];
    end endgenerate
    reg [539:0] queue;
    reg [5:0] used;
    wire launch=tick && position==owner && age>=units && east[540] && west[540];
    always @(posedge clk) begin
        if(launch) begin
            queue<=merged;
            used<=(6'd1<<units)-1'b1;
        end else if(|used) begin
            queue<=queue<<90;
            used<=used>>1;
        end
    end
    wire done,clip;
    wire signed [23:0] out_l,out_r;
    group_sum sum(clk,clear,!clear,launch,units,used[0],
                  queue[539:495],queue[494:450],done,out_l,out_r,clip);
    assign valid=done && !clear;
    assign pcm_l=valid ? out_l : 24'd0;
    assign pcm_r=valid ? out_r : 24'd0;
    assign clipped=valid && clip;
endmodule
