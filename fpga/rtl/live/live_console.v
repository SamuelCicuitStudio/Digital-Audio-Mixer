// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Consume the completed matrix and matching strip taps at the frame edge.
// Delay only the computed output by one frame. No stalls in the dry path.
module live_console(
    input wire clk,rst,tick,enable,complete,
    input wire [1:0] rate,
    input wire [11:0] inputs,available,
    input wire [287:0] taps,
    input wire [335:0] matrix,
    input wire wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    output wire [335:0] pcm,
    output reg [47:0] phones,
    output reg ready,
    output reg [31:0] status
);
    wire config_page=addr[15:8]==8'h0d;
    reg [335:0] dry;
    reg [11:0] allowed;
    reg [47:0] selected;
    reg [287:0] pfl;
    reg [8:0] time_slot;
    reg armed,late;
    wire [47:0] wet;
    wire wet_valid;
    wire [31:0] room_status;
    wire run=enable && (!tick || (complete && !armed));
    live_room effects(clk,rst,tick,run,rate,taps,matrix[335:288],
        wr && config_page,addr[7:0],data,wet,wet_valid,room_status);
    reg [47:0] send_main;
    wire [335:0] source={send_main,dry[287:0]};
    wire [13:0] allow={2'b11,allowed};
    wire [6:0] done;
    wire [223:0] pair_status;
    genvar i;
    generate for(i=0;i<7;i=i+1) begin: lane
        live_pair #(i==6) output_stage(clk,rst,armed && time_slot==80,run,
            allow[2*i+:2],source[48*i+:48],wr && addr[15:8]==8'h20+i,addr[7:0],data,
            pcm[48*i+:48],done[i],pair_status[32*i+:32]);
    end endgenerate

    // 0=off, 1=PFL (strip), 2=after output trim (mono), 3=Main stereo.
    // Gain Q1.15 up to unity. Cross a silent frame before changing source.
    reg [5:0] request,choice;
    reg [15:0] target,volume;
    wire [15:0] goal=choice==request ? target : 16'd0;
    wire [3:0] pick=choice[3:0];
    wire [1:0] kind=choice[5:4];
    reg [11:0] captured;
    reg signed [40:0] cue_l,cue_r;
    wire signed [16:0] gain={1'b0,volume};
    reg [23:0] mono;
    wire [31:0] ring0,ring1;
    live_ring a(clk,rst,tick && ready,enable && (!tick || ready),pcm,wr && addr==16'h0e00,data,ring0);
    live_ring b(clk,rst,tick && ready,enable && (!tick || ready),pcm,wr && addr==16'h0e01,data,ring1);
    always @(posedge clk) begin
        if(rst) begin request<=0; target<=0; end
        else if(wr && addr==16'h0d00) begin
            if(data[31:16]<=32768 && data[15:6]==0) begin
                request<=data[5:0]; target<=data[31:16];
            end else begin request<=0; target<=0; end
        end
        if(rst) late<=0;
        else if(tick && armed) late<=1;
        if(rst || !run || (tick && armed)) begin
            ready<=0; armed<=0; phones<=0; volume<=0; choice<=0; time_slot<=0;
        end else if(tick) begin
            ready<=0; armed<=1; time_slot<=1; allowed<=~inputs;
            dry<=matrix; pfl<=taps; captured<=available;
            if(volume<goal) volume<=goal-volume>1024 ? volume+1024 : goal;
            if(volume>goal) volume<=volume-goal>1024 ? volume-1024 : goal;
            if(volume==0) choice<=request;
        end else if(armed) begin
            time_slot<=time_slot+1'b1;
            if(time_slot==78) send_main<=wet_valid ? wet : dry[335:288];
            if(time_slot==466) begin
                if(kind==1 && pick<12 && captured[pick] && available[pick]) mono<=pfl[24*pick+:24];
                else if(kind==2 && pick<14) mono<=pcm[24*pick+:24];
                else mono<=0;
            end
            if(time_slot==467) selected<=kind==3 ? pcm[335:288] : {mono,mono};
            cue_l<=$signed(selected[23:0])*gain;
            cue_r<=$signed(selected[47:24])*gain;
            if(time_slot==471) begin
                phones<=(&done) ? {cue_r[38:15],cue_l[38:15]} : 0;
                ready<=&done; armed<=0;
            end
        end
        case(addr)
            16'h0d00: status<={volume,8'd0,late,ready,choice};
            16'h0d01,16'h0d02: status<=room_status;
            16'h0e00: status<=ring0;
            16'h0e01: status<=ring1;
            default: status<=addr[15:8]>=32 && addr[15:8]<=38 ? pair_status[32*addr[10:8]+:32] : 0;
        endcase
    end
endmodule
