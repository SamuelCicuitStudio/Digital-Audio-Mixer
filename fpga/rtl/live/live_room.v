// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Two 32768-sample delay lines and eight 8192-sample damped combs.
// Always local. One stereo port, five bounded transactions per frame.
// Unwritten storage is invalid even after a warm reset or time change.
module live_room(
    input wire clk,rst,tick,enable,
    input wire [1:0] rate,
    input wire [287:0] taps,
    input wire [47:0] main,
    input wire write,
    input wire [7:0] index,
    input wire [31:0] data,
    output reg [47:0] mix,
    output reg valid,
    output reg [31:0] status
);
    reg [15:0] distance,age,position;
    reg [15:0] target,settings;
    reg [15:0] sends[0:11];
    reg [15:0] frame_send[0:11];
    reg [287:0] inputs;
    reg [3:0] chan;
    reg [7:0] wet_delay,wet_room;
    reg signed [40:0] product;
    reg signed [43:0] sum;
    reg signed [23:0] feed_l,feed_r;
    reg [47:0] dry;
    reg use_main,select_main;
    reg miss;
    reg [3:0] mode;
    reg [2:0] line;
    reg [15:0] length_l,length_r;
    reg [15:0] read_l,read_r;
    reg [15:0] write_addr;
    reg signed [23:0] echo_l,echo_r;
    reg signed [23:0] tone_l[0:3],tone_r[0:3];
    reg signed [26:0] room_l,room_r;
    reg signed [23:0] delay_l,delay_r;
    reg signed [33:0] delayed_l,delayed_r;
    reg signed [36:0] reverb_l,reverb_r;
    reg [47:0] store_word;
    reg [23:0] bank_l[0:65535],bank_r[0:65535];
    reg [23:0] readout_l,readout_r;
    reg [3:0] present;
    wire active=|settings || |wet_room || |wet_delay;
    wire drop=(!enable || (tick && mode!=0));
    wire [1:0] tap=line[1:0]-1'b1;
    wire signed [24:0] damp_l=echo_l+$signed(present[tap] ? tone_l[tap] : 24'd0);
    wire signed [24:0] damp_r=echo_r+$signed(present[tap] ? tone_r[tap] : 24'd0);
    // 1/4 injection and 5/8 feedback. The stereo comb delays differ.
    wire signed [26:0] in_l=feed_l,in_r=feed_r;
    wire signed [26:0] back_l=damp_l,back_r=damp_r;
    wire signed [26:0] insert_l=line==0 ? (in_l>>>1)+(echo_l>>>2) :
                              (in_l>>>2)+(back_l>>>2)+(back_l>>>4);
    wire signed [26:0] insert_r=line==0 ? (in_r>>>1)+(echo_r>>>2) :
                              (in_r>>>2)+(back_r>>>2)+(back_r>>>4);
    function [23:0] sat;
        input signed [43:0] value;
        begin
            sat=value>8388607 ? 24'h7fffff : value< -8388608 ? 24'h800000 : value[23:0];
        end
    endfunction
    function [7:0] chase;
        input [7:0] now,want;
        begin chase=now<want ? now+1'b1 : now>want ? now-1'b1 : now; end
    endfunction
    always @(posedge clk) begin
        readout_l<=bank_l[read_l]; readout_r<=bank_r[read_r];
        if(mode==10 && !drop && !rst) begin
            bank_l[write_addr]<=store_word[23:0]; bank_r[write_addr]<=store_word[47:24];
        end
    end
    integer j;
    always @(posedge clk) begin
        status<={age,12'd0,miss,active,valid,mode!=0};
        if(rst) begin
            target<=12000; select_main<=1; settings<=0; miss<=0;
            for(j=0;j<12;j=j+1) sends[j]<=0;
        end else if(write) begin
            if(index==1 && data>=2 && data<=32767) target<=data[15:0];
            if(index==2 && data[31:17]==0) begin settings<=data[15:0]; select_main<=data[16]; end
            if(index>=16 && index<28) sends[index[3:0]]<=data<=32768 ? data[15:0] : 0;
        end
        if(rst || drop || !active) begin
            mode<=0; age<=0; valid<=0; present<=0; position<=0;
            wet_delay<=0; wet_room<=0; distance<=target; use_main<=select_main;
            if(!rst && enable && tick && mode!=0) miss<=1;
        end else if(tick) begin
            valid<=0; inputs<=taps; dry<=main;
            for(j=0;j<12;j=j+1) frame_send[j]<=sends[j];
            wet_delay<=chase(wet_delay,settings[7:0]);
            wet_room<=chase(wet_room,settings[15:8]);
            if(distance!=target || use_main!=select_main) begin
                age<=0; present<=0; distance<=target; use_main<=select_main;
                wet_delay<=0; wet_room<=0;
            end
            mode<=1; chan<=0; sum<=0; line<=0; room_l<=0; room_r<=0;
        end else case(mode)
            1: begin
                product<=$signed(inputs[23:0])*$signed({1'b0,frame_send[chan]});
                inputs<=inputs>>24; mode<=2;
            end
            2: begin
                sum<=sum+product; chan<=chan+1'b1; mode<=chan==11 ? 3 : 1;
            end
            3: begin
                feed_l<=use_main ? dry[23:0] : sat(sum>>>15);
                feed_r<=use_main ? dry[47:24] : sat(sum>>>15);
                mode<=4;
            end
            4: begin
                case(line)
                    0: begin length_l<=distance; length_r<=distance; end
                    1: begin length_l<=16'd1429<<rate; length_r<=16'd1493<<rate; end
                    2: begin length_l<=16'd1559<<rate; length_r<=16'd1613<<rate; end
                    3: begin length_l<=16'd1747<<rate; length_r<=16'd1789<<rate; end
                    default: begin length_l<=16'd1999<<rate; length_r<=16'd2017<<rate; end
                endcase
                mode<=5;
            end
            5: begin
                write_addr<=line==0 ? {1'b0,position[14:0]} : {1'b1,tap,position[12:0]};
                read_l<=line==0 ? {1'b0,position[14:0]-length_l[14:0]} :
                                  {1'b1,tap,position[12:0]-length_l[12:0]};
                read_r<=line==0 ? {1'b0,position[14:0]-length_r[14:0]} :
                                  {1'b1,tap,position[12:0]-length_r[12:0]};
                mode<=6;
            end
            6: mode<=7;
            7: begin
                echo_l<=age>=length_l ? readout_l : 0;
                echo_r<=age>=length_r ? readout_r : 0;
                mode<=8;
            end
            8: begin
                store_word<={insert_r[23:0],insert_l[23:0]};
                if(line==0) begin delay_l<=echo_l; delay_r<=echo_r; end
                else begin
                    tone_l[tap]<=damp_l[24:1]; tone_r[tap]<=damp_r[24:1]; present[tap]<=1;
                    room_l<=room_l+echo_l; room_r<=room_r+echo_r;
                end
                mode<=10;
            end
            10: begin line<=line+1'b1; mode<=line==4 ? 11 : 4; end
            11: begin
                delayed_l<=delay_l*$signed({1'b0,wet_delay}); delayed_r<=delay_r*$signed({1'b0,wet_delay});
                reverb_l<=room_l*$signed({1'b0,wet_room}); reverb_r<=room_r*$signed({1'b0,wet_room});
                mode<=12;
            end
            12: begin
                mix[23:0]<=sat($signed(dry[23:0])+(delayed_l>>>8)+(reverb_l>>>10));
                mix[47:24]<=sat($signed(dry[47:24])+(delayed_r>>>8)+(reverb_r>>>10));
                if(age!=65535) age<=age+1'b1;
                position<=position+1'b1; valid<=1; mode<=0;
            end
        endcase
    end
endmodule
