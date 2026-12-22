// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Internal integration profile. All control, tick, management and byte
// interfaces are synchronous to clk. Only the two TDM ports use other clocks.
module betty_system(
`ifdef BETTY_FX3
    input wire fx_clk,fx_online,fx_read,fx_strobe,host_stream,
    inout wire [15:0] fx_dq,
    output wire fx_ready,
`endif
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
`ifdef BETTY_LIVE
    ,input wire hard_reset
`endif
);
    wire [11:0] inputs,changed;
    wire [5:0] level;
    wire started;
    wire [31:0] transaction,profile;
    wire [287:0] drive;
    reg [11:0] bypass;
    wire [1:0] rate;
    wire join_asked;
`ifdef BETTY_POWER_PREVIEW
    wire local_permit,rack_permit,usb_audio;
    wire [31:0] power_status;
    betty_power_lease lease(clk,rst,wr && addr==16'h0c00,data,
        local_permit,rack_permit,usb_audio,power_status);
    // SAI carries a stereo file stream when the MCU owns a USB drive.
    // attached is the MCU stream-ready handshake, not just CC detection.
    wire storage=power_status[8];
`else
    wire local_permit=1'b1, rack_permit=1'b1, usb_audio=1'b1;
    wire storage=1'b0;
`endif
    wire join_group=join_asked && rack_permit;
    wire running=local_permit && (!join_asked || rack_permit);
`ifdef BETTY_FX3
    wire usb_attached=running && power_status[5] && attached;
`else
    wire usb_attached=running && (usb_audio || storage) && attached;
`endif
    wire [21:0] link_tx;
    wire tx_pending,mix_ready;
    assign link_out=rack_permit ? link_tx : 0;
`ifdef BETTY_LIVE
    wire net_reset=rst || !network_up;
    wire receive_enable=network_up;
    assign tx_valid=network_up && tx_pending;
`else
    wire net_reset=rst;
    wire receive_enable=running;
    assign tx_valid=running && tx_pending;
`endif
    assign audio_ready=running && mix_ready;
    flex_guard flex(clk,rst,tick,wr && addr==0,wr && addr==12,data,
        inputs,rate,join_asked,started,changed,level,transaction,profile);
    reg [63:0] now,tag;
    reg [15:0] slack;
    reg [47:0] device_mac,peer_mac;
    reg [31:0] device_ip,peer_ip,net_epoch;
    reg [5:0] delay;
    reg [7:0] page;
    wire [31:0] group_status,mix_status;
    wire [383:0] analog,usb;
    wire [335:0] outputs;
`ifdef BETTY_LIVE
    wire [335:0] mixed;
    wire [287:0] pre_fader;
    wire [47:0] cue;
    wire live_ready;
    wire [31:0] live_status;
`endif
    wire [287:0] raw;
    wire [71:0] active;
    wire [24:0] playback;
    wire [23:0] aligned;
    wire adc_valid,usb_valid,net_valid,owner;
    wire serve=running && owner && network_up && host_session;
    wire [31:0] rejected,lost,bad,drops,overruns,arrival;
    wire [31:0] usb_count,usb_time;
    wire [3:0] pl,cl,adc_depth;
    wire [4:0] adc_errors,usb_errors;
    wire [159:0] adc_counts,usb_counts;
    wire [8:0] high,queue_level;
    wire [31:0] late,duplicate;
    reg have_adc,have_usb,have_net;
    // An invalid FLEX state freezes the physical direction until reset.
    // Stop admitting local samples and enqueuing nonzero DAC words now.
    wire flex_fault=transaction[26:24]==3'd7;
`ifdef BETTY_FX3
    wire host_grant=running && host_stream && (storage || power_status[6]) &&
                    !mute && !flex_fault && (!join_group || owner);
`endif
    wire [11:0] input_hold;
    wire [31:0] guard_status;
    input_guard guard(clk,rst,tick,started,inputs,changed,flex_fault,
        wr && addr[15:4]==12'h0a0,addr[7:4]==0 ? addr[3:0] : 4'hf,data,input_hold,guard_status);
    wire [11:0] local_valid=inputs & ~input_hold & {12{running && have_adc && !flex_fault}} & ~(changed & {12{level==0}});
    reg [287:0] local_capture;
    reg use_group,group_available;
    reg [1:0] capture_start;
    // Preserve the ownership and local-input snapshot at clock 6. The
    // aligned group and local streams both start at clock 9.
    wire [23:0] capture=use_group ? (group_available ? aligned : 24'd0) :
        local_capture[23:0];
    always @(posedge clk) begin
        capture_start<={capture_start[0],delay[5]};
        if(delay[5]) begin
            use_group<=join_group && owner;
            group_available<=|active;
            local_capture<=raw;
        end else if(!(|capture_start)) local_capture<=local_capture>>24;
    end
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: local_source
        // Only one side of a socket is active. Register the scale before
        // the strip launch or DAC tick. Unchanged channels bypass it.
        wire signed [23:0] audio=inputs[i] ? analog[24*i+:24] : outputs[24*i+:24];
        reg signed [30:0] ramped;
        always @(posedge clk) ramped<=audio*$signed({1'b0,level});
        wire [23:0] value=changed[i] ? (level==0 ? 24'd0 : ramped[28:5]) : audio;
        assign raw[24*i+:24]=local_valid[i] ? value : 0;
        assign drive[24*i+:24]=inputs[i] ? 0 : value;
    end endgenerate
    // Previous completed frame is enqueued at a fixed tick, independent of
    // the number of jobs in the current scene.
`ifdef BETTY_AUX_PREVIEW
    // Simulation-only output study. No new physical pins or analog permissions.
    wire [287:0] flex_playback;
    wire [31:0] aux_status;
    aux_listen monitor(clk,rst,tick,wr,addr,data,started,mute || flex_fault || !running,
        inputs,changed,input_hold,drive,flex_playback,aux_status);
`else
    wire [287:0] flex_playback=drive;
`endif
`ifdef BETTY_LIVE
    wire live_enable=running && !mute && !flex_fault;
    live_console desk(clk,rst,tick,live_enable,mix_ready,rate,inputs,local_valid,pre_fader,
        mixed,wr,addr,data,outputs,cue,live_ready,live_status);
    wire [383:0] dac_word=live_enable && mix_ready && live_ready ?
        {cue,outputs[335:288],flex_playback} : 0;
    wire converter_on=live_enable;
`else
    wire converter_on=1'b1;
    wire [383:0] dac_word=audio_ready && !mute && !flex_fault ? {48'b0,outputs[335:288],flex_playback} : 0;
`endif
    audio_bridge converters(.clk(clk),.rst(rst),.bclk(adc_clk),.fs(adc_fs),
`ifdef BETTY_LIVE
        .hard_reset(hard_reset),
`endif
        .attached(converter_on),.linked(1'b0),.master(1'b1),.sd_in(adc_in),.sd_out(dac_out),
        .tick(tick),.tx_we(tick),.tx(dac_word),.rx(analog),.valid(adc_valid),
        .playback_level(adc_depth),.faults(adc_errors),.counts(adc_counts));
    // Reopening the controller must not expose converter samples queued
    // before the grant. Allow the input FIFO Gray pointer to synchronize,
    // then skip its entire occupancy and the one serial frame in progress.
    // Count completed converter reads, never elapsed ticks or USB clocks.
    reg [2:0] settle;
    reg [3:0] skip_adc;
    reg capture_ready,cold;
    always @(posedge clk) begin
        if(rst) begin
            // Global reset empties both bridges. Preserve the first frame
            // only if permission is continuous from reset through startup.
            cold<=1;
            capture_ready<=1;
            settle<=0;
            skip_adc<=0;
        end else if(!usb_enabled) begin
            settle<=4;
            skip_adc<=0;
            if(!cold || !usb_attached || (join_group && !owner)) capture_ready<=0;
        end else begin
            cold<=0;
            if(settle!=0) begin
                settle<=settle-1'b1;
                if(settle==1) skip_adc<=adc_depth+1'b1;
            end else if(adc_valid && !capture_ready) begin
                if(skip_adc!=0) skip_adc<=skip_adc-1'b1;
                else capture_ready<=1;
            end
        end
    end
`ifdef BETTY_FX3
    // HOST records MAIN L/R. Never substitute its stereo frame for DAW inputs.
    wire [287:0] recording=host_grant ? {240'd0,dac_word[335:288]} : 288'd0;
    wire [287:0] sai_return={240'd0,usb[47:0]};
`else
    wire [287:0] recording=!capture_ready ? 288'd0 :
        storage ? {240'd0,dac_word[335:288]} : raw;
    wire [287:0] sai_return=storage ? {240'd0,usb[47:0]} : usb[287:0];
`endif
    // Independent USB audio paths.
`ifdef BETTY_FX3
    wire fx_valid,fx_enabled,fx_lost,sai_enabled;
    wire [5:0] fx_level;
    wire [287:0] fx_return;
    wire fx_grant=usb_attached && !mute &&
                  !flex_fault && (!join_group || owner);
    wire [287:0] fx_capture=capture_ready && fx_grant ? raw : 288'd0;
    wire [47:0] fx_main=fx_grant ? dac_word[335:288] : 48'd0;
    fx3_pcm computer(.clk(clk),.reset(rst),.tick(tick),.grant(fx_grant),
        .capture(fx_capture),.main_pair(fx_main),.playback(fx_return),.valid(fx_valid),
        .pclk(fx_clk),.online(fx_online),.read_bus(fx_read),
        .strobe(fx_strobe),.ready(fx_ready),.dq(fx_dq),
        .enabled(fx_enabled),.level(fx_level),.lost(fx_lost));
    assign usb_enabled=fx_enabled;
    // DAW owns the local return while selected, including USB underruns.
    wire host_return=host_grant && sai_enabled && !attached;
    wire [287:0] returns=host_return ? sai_return : fx_return;
    wire local_return_valid=host_return ? usb_valid : fx_valid;
    wire local_return_on=(fx_enabled || host_return);
`else
    wire [287:0] returns=sai_return;
    wire local_return_valid=usb_valid;
    wire local_return_on=usb_enabled;
`endif
`ifdef BETTY_LIVE
    localparam SAI_CAPTURE=2;
`else
    localparam SAI_CAPTURE=1;
`endif
    audio_bridge #(8,2,0,0,SAI_CAPTURE,1) controller(.clk(clk),.rst(rst),.bclk(usb_clk),.fs(usb_fs),
`ifdef BETTY_LIVE
        .hard_reset(hard_reset),
`endif
`ifdef BETTY_FX3
        .attached(host_grant),.enabled(sai_enabled),
`else
        .attached(usb_attached),.enabled(usb_enabled),
`endif
        .linked(join_group),.master(owner),.sd_in(usb_in),.sd_out(usb_out),
        .tick(tick),.tx_we(tick),.tx({96'd0,recording}),.rx(usb),.valid(usb_valid),
        .playback_level(pl),.capture_level(cl),.sample_count(usb_count),.last_frame_time(usb_time),
        .faults(usb_errors),.counts(usb_counts));

    system_group #(1) group(clk,rst,tick,delay[2],join_group,heartbeat,now,tag,
        wr && addr[15:8]==2,addr[7:0],data,group_status,local_valid,raw,
        have_net && running && network_up && host_session,playback[23:0],
        rack_permit ? link_in : 22'd0,link_tx,owner,active,aligned,network_up && running,host_session && running);
    betty_network #(72,8,1) network(clk,net_reset,tick,now,serve ? slack : 16'hffff,
        device_mac,peer_mac,device_ip,peer_ip,net_epoch,{6'd0,rate},capture,playback,net_valid,
        rx_valid && receive_enable,rx_data,tx_pending,tx_data,write,last,mgmt_byte,writable,consume,
        management,mgmt_last,mgmt_head,lost,rejected,high,bad,drops,overruns,arrival,serve,
        queue_level,late,duplicate);
    system_mixer #(1) mixer(clk,rst,tick,wr,addr,data,tag[31:0],bypass,inputs,raw,returns,
        aligned,playback,active,local_valid,have_usb && local_return_on,have_net && serve,
`ifdef BETTY_LIVE
        mixed,mix_ready,mix_status,pre_fader);
`else
        outputs,mix_ready,mix_status);
`endif
    always @(posedge clk) begin
        if(rst) begin
            bypass<=0;
            now<=0; tag<=0; slack<=0; delay<=0;
            have_adc<=0; have_usb<=0; have_net<=0;
            device_mac<=48'h020000000001; peer_mac<=48'h020000000002;
            device_ip<=32'hc0000201; peer_ip<=32'hc0000202; net_epoch<=7;
        end else begin
            delay<={delay[4:0],tick};
            if(wr && addr==11) bypass<=data[11:0];
            if(wr && !started && !tick) case(addr)
                4: device_mac[31:0]<=data;
                5: device_mac[47:32]<=data[15:0];
                6: peer_mac[31:0]<=data;
                7: peer_mac[47:32]<=data[15:0];
                8: device_ip<=data;
                9: peer_ip<=data;
                10: net_epoch<=data;
            endcase
            if(tick) begin
                now<=now+1'b1; tag<=now;
                slack<=rate==0 ? 2603 : rate==1 ? 1301 : 650;
            end else if(slack!=0) slack<=slack-1'b1;
            if(delay[0]) begin
                have_adc<=adc_valid; have_usb<=local_return_valid; have_net<=net_valid;
            end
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
            11: local_status<={14'd0,queue_level,high};
            14: local_status<=late;
            15: local_status<=duplicate;
            12: local_status<=transaction;
            13: local_status<=profile;
            16: local_status<=adc_counts[31:0];
            17: local_status<=adc_counts[63:32];
            18: local_status<=adc_counts[95:64];
            19: local_status<=adc_counts[127:96];
            20: local_status<=adc_counts[159:128];
            21: local_status<=usb_counts[31:0];
            22: local_status<=usb_counts[63:32];
            23: local_status<=usb_counts[95:64];
            24: local_status<=usb_counts[127:96];
            25: local_status<=usb_counts[159:128];
`ifdef BETTY_FX3
            26: local_status<={22'd0,host_return,sai_enabled,fx_lost,fx_enabled,fx_level};
`endif
            default: local_status<=0;
        endcase
        case(page)
            1,3: status<=mix_status;
            2: status<=group_status;
            10: status<=guard_status;
`ifdef BETTY_POWER_PREVIEW
            12: status<=power_status;
`endif
`ifdef BETTY_AUX_PREVIEW
            11: status<=aux_status;
`endif
`ifdef BETTY_LIVE
            13,14,32,33,34,35,36,37,38: status<=live_status;
`endif
            default: status<=local_status;
        endcase
    end
endmodule


// Direction changes are coordinated with a trusted, separate MCU. This
// block has no way to sense analog voltages or operate physical switches.
// The MCU must prove isolation and drain old serial data before confirming.
module flex_guard(
    input wire clk,rst,tick,request,confirm,
    input wire [31:0] data,
    output reg [11:0] inputs,
    output reg [1:0] rate,
    output reg linked,started,
    output reg [11:0] changed,
    output reg [5:0] level,
    output wire [31:0] transaction,
    output wire [31:0] summary
);
    localparam IDLE=0, DOWN=1, DRAIN=2, MUTED=3, ISOLATED=4, APPLY=5, UP=6, FAULT=7;
    reg [2:0] state;
    reg [11:0] target,nonce;
    reg [7:0] rejects;
    wire legal=data[31:21]==0 && data[17:12]==0 && data[19:18]!=3;
    wire cold=!started && !tick;
    wire same_profile=data[20:18]=={linked,rate};
    wire matches=data[23:0]=={nonce,target};
    assign transaction={5'b0,state,nonce,target};
    assign summary={rejects,started,linked,rate,level,2'b0,inputs};
    always @(posedge clk) begin
        if(rst) begin
            inputs<=12'h03f; target<=12'h03f; changed<=0;
            linked<=0; rate<=1; state<=IDLE; level<=32;
            nonce<=0; rejects<=0; started<=0;
        end else if(state==FAULT) begin
            // Sticky containment. This must also work with a stopped tick,
            // pending acknowledgements or a direction request on this edge.
            state<=FAULT;
            changed<=12'hfff;
            level<=0;
            started<=1;
        end else begin
            if(tick) begin
                started<=1;
                case(state)
                    DOWN: begin
                        level<=level-1'b1;
                        if(level==1) state<=DRAIN;
                    end
                    // One complete muted enqueue before the MCU can acknowledge.
                    DRAIN: state<=MUTED;
                    APPLY: begin
                        inputs<=target;
                        state<=UP;
                    end
                    UP: begin
                        level<=level+1'b1;
                        if(level==31) begin changed<=0; state<=IDLE; end
                    end
                endcase
            end
            if(request) begin
                if(!legal || confirm || state!=IDLE || (!cold && !same_profile))
                    rejects<=rejects+1'b1;
                else if(cold) begin
                    inputs<=data[11:0]; target<=data[11:0];
                    linked<=data[20]; rate<=data[19:18];
                end else if(inputs!=data[11:0]) begin
                    nonce<=nonce+1'b1;
                    target<=data[11:0];
                    changed<=inputs ^ data[11:0];
                    state<=DOWN;
                end
            end else if(confirm) begin
                if(matches && state==MUTED && data[31:24]==8'h51) state<=ISOLATED;
                else if(matches && state==ISOLATED && data[31:24]==8'ha2) state<=APPLY;
                else rejects<=rejects+1'b1;
            end
        end
    end
endmodule

// Digital interlock only. Readback never drives a physical switch.
// The supervisor verifies the analog path independently on every refresh.
module input_guard #(parameter LEASE=12500000, TICK_LIMIT=4095) (
    input wire clk,rst,tick,started,
    input wire [11:0] inputs,changed,
    input wire fault,write,
    input wire [3:0] index,
    input wire [31:0] command,
    output reg [11:0] held,
    output reg [31:0] status
);
    reg [11:0] hold_request,quiet,intent,confirmed,blocked;
    reg [15:0] token[0:11];
    reg [23:0] remaining[0:11];
    reg [11:0] gap;
    wire [7:0] op=command[31:24];
    wire [7:0] flags=command[7:0];
    wire stalled=gap==TICK_LIMIT;
    always @(posedge clk) begin
        if(rst || tick) gap<=0;
        else if(!stalled) gap<=gap+1'b1;
        if(rst) begin
            held<=0; quiet<=0;
        end else if(tick) begin
            held<=hold_request;
            quiet<=held & hold_request;
        end
        status<=0;
        if(index<12) status<={token[index],8'b0,started,inputs[index],blocked[index],
            confirmed[index],intent[index],quiet[index],held[index],hold_request[index]};
    end
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: socket
        wire select=write && index==i;
        wire current=command[23:8]==token[i];
        wire stable=started && inputs[i] && !changed[i] && !fault && !stalled;
        wire expire=intent[i] && remaining[i]==0;
        always @(posedge clk) begin
            if(rst) begin
                token[i]<=0; remaining[i]<=0; hold_request[i]<=0;
                intent[i]<=0; confirmed[i]<=0; blocked[i]<=0;
            end else if((select && op==8'h10) || ((expire || !stable) &&
                        (intent[i] || (hold_request[i] && !blocked[i])))) begin
                // OFF and fault always win. Saturate to prevent token reuse.
                if(!(&token[i])) token[i]<=token[i]+1'b1;
                remaining[i]<=0; hold_request[i]<=1; intent[i]<=0;
                confirmed[i]<=0; blocked[i]<=!stable || expire;
            end else begin
                if(remaining[i]!=0) remaining[i]<=remaining[i]-1'b1;
                if(select && stable && current && !(&token[i]) && token[i]!=0) begin
                    // 0x11 arms only an already muted, independently cleared
                    // mic XLR input. 0x12 supplies continuing verification.
                    if(op==8'h11 && flags==8'h1f && hold_request[i] && quiet[i] && held[i]
                       && !blocked[i] && !intent[i]) begin
                        remaining[i]<=LEASE-1; intent[i]<=1;
                    end else if(op==8'h12 && intent[i]) begin
                        if(flags==8'h3f) begin
                            remaining[i]<=LEASE-1; confirmed[i]<=1;
                        end else begin
                            intent[i]<=0; confirmed[i]<=0; blocked[i]<=1;
                            hold_request[i]<=1; token[i]<=token[i]+1'b1;
                        end
                    end else if(op==8'h13 && hold_request[i] && quiet[i] && !blocked[i]
                        && ((intent[i] && confirmed[i] && flags==8'h3f) ||
                            (!intent[i] && flags==8'h14))) begin
                        hold_request[i]<=0;
                    end
                end
            end
        end
    end endgenerate
endmodule
