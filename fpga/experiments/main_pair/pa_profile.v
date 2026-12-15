// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// B31 experiment. The normal bus is the only configuration interface.
// An aborted, repeated or late upload locks this path out until reset.
module pa_profile(
    input wire clk,rst,locked,wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    input wire [2:0] units,position,
    input wire stage_error,configured,
    output wire write_cfg,commit,permit,
    output reg [215:0] pan_l,pan_r,
    output wire [2:0] owner,
    output wire [15:0] scene,
    output wire [31:0] status
);
    reg [9:0] count;
    reg [31:0] digest;
    reg [24:0] header;
    reg armed,rejected;
    assign owner=header[2:0];
    assign scene=header[24:9];
    wire match=header[8:3]=={position,units};
    wire descriptor=addr==16'h0a00 && count==0 && data[31:16]!=0 &&
        data[15:9]==0 && data[5:3]>=2 && data[5:3]<=6 &&
        data[8:6]<data[5:3] && data[2:0]<data[5:3];
    wire level=addr[15:8]==8'h0a && count>=1 && count<=24 &&
        addr[7:0]==count[7:0] && data[31:18]==0;
    wire preset=addr[15:10]==6'd3 && count>=25 && count<610 &&
        addr[9:0]==count-10'd25;
    wire finish=addr==16'h0a19 && count==610 && data==digest;
    wire select_pa=wr && (addr[15:8]==8'h0a || addr[15:10]==6'd3);
    wire allow=select_pa && !rst && !locked && !armed && !rejected && !stage_error;
    assign write_cfg=allow && preset;
    assign commit=allow && finish;
    assign permit=armed && configured && match && !rejected && !stage_error;
    assign status={scene,header[8:0],permit,match,configured,stage_error,
                   rejected,armed,count!=0};

    always @(posedge clk) begin
        if(rst) begin
            count<=0; armed<=0; rejected<=0;
            header<=0; digest<=32'h42545901;
            pan_l<=0; pan_r<=0;
        end else if(select_pa) begin
            if(!allow || !(descriptor || level || preset || finish)) rejected<=1;
            else if(finish) armed<=1;
            else begin
                count<=count+1'b1;
                digest<={digest[26:0],digest[31:27]} ^ data;
                if(descriptor) header<={data[31:16],data[8:0]};
                if(level && count<=12) pan_l<={data[17:0],pan_l[215:18]};
                if(level && count>12) pan_r<={data[17:0],pan_r[215:18]};
            end
        end
    end
endmodule
