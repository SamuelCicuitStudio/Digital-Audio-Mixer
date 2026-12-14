// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Internal integration profile. All control, tick, management and byte
// interfaces are synchronous to clk. Only the two TDM ports use other clocks.
module betty_system(
    input wire clk,rst,tick,mute,heartbeat,attached,
    input wire wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    output reg [31:0] status,
    input wire adc_clk,adc_fs,usb_clk,usb_fs,
    input wire [1:0] adc_in,usb_in,
    output wire [1:0] dac_out,usb_out,
    input wire [21:0] link_in,
    output wire [21:0] link_out,
    input wire rx_valid,
    input wire [7:0] rx_data,
    output wire tx_valid,
    output wire [7:0] tx_data,
    input wire write,last,
    input wire [7:0] mgmt_byte,
    output wire writable,
    input wire consume,
    output wire management,mgmt_last,
    output wire [7:0] mgmt_head,
    output wire audio_ready,usb_enabled,
    input wire network_up,host_session
);
    reg [11:0] inputs;
    reg [11:0] bypass;
    reg [1:0] rate;
    reg join_group;
    reg [63:0] now,tag;
    reg [15:0] slack;
    reg [47:0] device_mac,peer_mac;
    reg [31:0] device_ip,peer_ip,net_epoch;
    reg [5:0] delay;
    reg [7:0] page;
    wire [31:0] group_status,mix_status;
    wire [383:0] analog,usb;
    wire [335:0] outputs;
    wire [287:0] raw;
    wire [71:0] active;
    wire [1727:0] playback,aligned;
    wire adc_valid,usb_valid,net_valid,owner;
    wire serve=owner && network_up && host_session;
    wire [31:0] rejected,lost,bad,drops,overruns,arrival;
    wire [31:0] usb_count,usb_time;
    wire [3:0] pl,cl;
    wire [4:0] adc_errors,usb_errors;
    wire [2:0] high;
    reg have_adc,have_usb,have_net;
    wire [11:0] local_valid=inputs & {12{have_adc}};
    reg [1727:0] capture;
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: local_source
        assign raw[24*i+:24]=local_valid[i] ? analog[24*i+:24] : 0;
    end endgenerate
    // Previous completed frame is enqueued at a fixed tick, independent of
    // the number of jobs in the current scene.
    wire [383:0] dac_word=audio_ready && !mute ? {48'b0,outputs} : 0;
    audio_bridge converters(.clk(clk),.rst(rst),.bclk(adc_clk),.fs(adc_fs),
        .attached(1'b1),.linked(1'b0),.master(1'b1),.sd_in(adc_in),.sd_out(dac_out),
        .tick(tick),.tx_we(tick),.tx(dac_word),.rx(analog),.valid(adc_valid),.faults(adc_errors));
    audio_bridge #(8,2,0,0,1,1) controller(.clk(clk),.rst(rst),.bclk(usb_clk),.fs(usb_fs),
        .attached(attached),.linked(join_group),.master(owner),.sd_in(usb_in),.sd_out(usb_out),
        .tick(tick),.tx_we(tick),.tx({96'd0,raw}),.rx(usb),.valid(usb_valid),.enabled(usb_enabled),
        .playback_level(pl),.capture_level(cl),.sample_count(usb_count),.last_frame_time(usb_time),
        .faults(usb_errors));

    system_group group(clk,rst,tick,delay[2],join_group,heartbeat,now,tag,
        wr && addr[15:8]==2,addr[7:0],data,group_status,local_valid,raw,
        have_net && serve,playback,link_in,link_out,owner,active,aligned,network_up,host_session);
    betty_network #(72) network(clk,rst,tick,now,slack,
        device_mac,peer_mac,device_ip,peer_ip,net_epoch,{6'd0,rate},capture,playback,net_valid,
        rx_valid,rx_data,tx_valid,tx_data,write,last,mgmt_byte,writable,consume,
        management,mgmt_last,mgmt_head,lost,rejected,high,bad,drops,overruns,arrival,serve);
    system_mixer mixer(clk,rst,tick,wr,addr,data,tag[31:0],bypass,inputs,raw,usb[287:0],
        aligned,playback,active,local_valid,have_usb && usb_enabled,have_net && serve,
        outputs,audio_ready,mix_status);
    always @(posedge clk) begin
        if(rst) begin
            inputs<=12'h03f; bypass<=0; rate<=1; join_group<=0;
            now<=0; tag<=0; slack<=0; delay<=0;
            have_adc<=0; have_usb<=0; have_net<=0; capture<=0;
            device_mac<=48'h020000000001; peer_mac<=48'h020000000002;
            device_ip<=32'hc0000201; peer_ip<=32'hc0000202; net_epoch<=7;
        end else begin
            delay<={delay[4:0],tick};
            if(wr) case(addr)
                0: begin
                    inputs<=data[11:0]; rate<=data[19:18]; join_group<=data[20];
                end
                4: device_mac[31:0]<=data;
                5: device_mac[47:32]<=data[15:0];
                6: peer_mac[31:0]<=data;
                7: peer_mac[47:32]<=data[15:0];
                8: device_ip<=data;
                9: peer_ip<=data;
                10: net_epoch<=data;
                11: bypass<=data[11:0];
            endcase
            if(tick) begin
                now<=now+1'b1; tag<=now;
                slack<=rate==0 ? 2603 : rate==1 ? 1301 : 650;
            end else if(slack!=0) slack<=slack-1'b1;
            if(delay[0]) begin
                have_adc<=adc_valid; have_usb<=usb_valid; have_net<=net_valid;
            end
            if(delay[5]) capture<=join_group && owner ? aligned : {1440'd0,raw};
        end
    end
    reg [31:0] local_status;
    always @(posedge clk) begin
        page<=addr[15:8];
        case(addr[4:0])
            0: local_status<=now[31:0];
            1: local_status<=now[63:32];
            2: local_status<={12'd0,pl,cl,adc_errors,usb_errors,usb_enabled,owner};
            3: local_status<=usb_count;
            4: local_status<=usb_time;
            5: local_status<=lost;
            6: local_status<=rejected;
            7: local_status<=bad;
            8: local_status<=drops;
            9: local_status<=overruns;
            10: local_status<=arrival;
            11: local_status<={29'd0,high};
            default: local_status<=0;
        endcase
        case(page)
            1: status<=mix_status;
            2: status<=group_status;
            default: status<=local_status;
        endcase
    end
endmodule
