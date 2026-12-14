// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Adjacent management windows carry a list of IDs nearest first. A port
// with no heartbeat advertises zero neighbours. Propagate at most six hops.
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
    reg [15:0] ids [0:6];
    reg [15:0] leader;
    reg duplicate;
    reg [1:0] stable;
    reg [95:0] old_a,old_b;
    reg [2:0] old_left,old_right;
    reg [15:0] old_uid;
    integer i,j;
    always @* begin
        for(i=0;i<6;i=i+1) begin
            if(i<count_a) ids[i]=path_a[16*i+:16];
            else ids[i]=path_b>>((i-count_a)*16);
        end
        ids[6]=uid;
        leader=uid;
        duplicate=!uid;
        for(i=0;i<6;i=i+1) begin
            if(i<length-1) begin
                if(!ids[i] || ids[i]==uid) duplicate=1;
                if(ids[i]==preferred || (leader!=preferred && ids[i]<leader)) leader=ids[i];
                for(j=0;j<i;j=j+1)
                    if(ids[i]==ids[j]) duplicate=1;
            end
        end
    end
    wire altered=path_a!=old_a || path_b!=old_b || uid!=old_uid ||
                 count_a!=old_left || count_b!=old_right || elected!=leader;
    always @(posedge clk) begin
        if(rst) begin
            send_a<=0; send_b<=0; to_a<=0; to_b<=0;
            position<=0; units<=0; elected<=0;
            ready<=0; changed<=0; fault<=0; stable<=0;
            old_a<=0; old_b<=0; old_left<=0; old_right<=0; old_uid<=0;
        end else begin
            changed<=0;
            if(poll) begin
                send_a<=count_b>=6 ? 7 : count_b+1'b1;
                send_b<=count_a>=6 ? 7 : count_a+1'b1;
                to_a<={path_b[79:0],uid};
                to_b<={path_a[79:0],uid};
                position<=count_a;
                units<=length[2:0];
                elected<=leader;
                old_a<=path_a; old_b<=path_b; old_uid<=uid;
                old_left<=count_a; old_right<=count_b;
                changed<=altered;
                fault<=duplicate || length>6;
                if(duplicate || length>6 || altered) begin
                    stable<=0; ready<=0;
                end else if(stable==2) ready<=1;
                else stable<=stable+1'b1;
            end
        end
    end
endmodule
