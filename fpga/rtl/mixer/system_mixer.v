// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Twelve independent mono strips run concurrently with the 180-entry source load.
// Reserve the final part of each frame for a two-pass routing transition.
module system_mixer #(parameter STREAM=0) (
    input wire clk,rst,tick,wr,
    input wire [15:0] addr,
    input wire [31:0] data,frame,
    input wire [11:0] bypass,
    input wire [11:0] inputs,
    input wire [287:0] adc,usb,
    input wire [(STREAM ? 24 : 1728)-1:0] linked,
    input wire [(STREAM ? 25 : 1728)-1:0] network,
    input wire [71:0] link_valid,
    input wire [11:0] local_valid,
    input wire usb_valid,net_valid,
    output wire [335:0] dac,
    output reg complete,
    output wire [31:0] status
`ifdef BETTY_LIVE
    ,output wire [287:0] pre_fader
`endif
);
    reg [11:0] select_input,live,active;
    reg [31:0] apply_at;
    reg [7:0] generation;
    reg [9:0] phase, high_water;
    reg [31:0] overruns,uncaptured;
    reg [31:0] misses,clips,partials;
    reg error;
    reg [335:0] outputs;
    wire [11:0] ready,loaded,pending,fault,bank,done,clipped;
    wire [287:0] wet;
    wire [287:0] observed_eq,observed_wet;
`ifdef BETTY_LIVE
    assign pre_fader=observed_wet;
`endif
    wire [227:0] detail;
    wire [11:0] eq_outside;
    reg [11:0] strip_clips;
    reg [13:0] output_clips;
    wire [203:0] gain;
    wire cfg=wr && addr[15:10]==6'd1;
    wire swap=wr && (addr==16'h0800 || addr==16'h0801);
`ifdef BETTY_LIVE
    // The ADC FIFO publishes at tick, validity follows one core edge later.
    // Snapshot the qualified word before the DSP multiplier. The former
    // permit-to-DSP path included a counter decode and direction ramp.
    reg [287:0] strip_input;
    always @(posedge clk) if(phase==2) strip_input<=adc;
    wire launch=phase==3;
`else
    wire [287:0] strip_input=adc;
    wire launch=phase==2;
`endif
    genvar i;
    generate
        for(i=0;i<12;i=i+1) begin: lanes
            wire signed [31:0] tap;
            wire use_tap=live[i] && local_valid[i];
            assign eq_outside[i]=use_tap && tap[31:27]!={5{tap[27]}};
            assign observed_eq[24*i+:24]=!use_tap ? 0 : eq_outside[i] ?
                (tap[31] ? 24'h800000 : 24'h7fffff) : tap[27:4];
            assign observed_wet[24*i+:24]=use_tap ? wet[24*i+:24] : 0;
            betty_strip #(1) strip(clk,rst,launch,bypass[i],strip_input[24*i+:24],24'd0,24'd0,
                cfg && select_input[i],swap && select_input[i],addr[9:0],data,
                ready[i],loaded[i],pending[i],fault[i],bank[i],done[i],clipped[i],
                wet[24*i+:24],,gain[17*i+:17],tap,detail[19*i+:19]);
        end
        for(i=0;i<12;i=i+1) begin: direction
            assign dac[24*i+:24]=inputs[i] ? 0 : outputs[24*(i+2)+:24];
        end
    endgenerate
    assign dac[335:288]=outputs[47:0];
    wire [23:0] ordinary_sample;
    reg [179:0] presence;
    reg [287:0] processed;
    reg [11:0] process_valid;
    reg [7:0] src;
    wire [11:0] wet_valid=local_valid & live;
    wire ordinary=phase>=9 && phase<=188;
    wire insert=phase>=231 && phase<=242;
    wire [23:0] sample=insert ? processed[23:0] : ordinary_sample;
    generate if(STREAM) begin: sample_stream
        // The first 36 source IDs are local. Delay the LINK words by
        // exactly that many clocks to retain the existing matrix order.
        reg [863:0] first_sources,link_delay;
        // NETWORK words arrive at 4..75 and are consumed at 117..188.
        reg [2711:0] network_delay;
        reg load,network_held;
        always @(posedge clk) begin
            load<=!rst && !tick && phase==7;
            link_delay<={linked,link_delay[863:24]};
            network_delay<={network[23:0],network_delay[2711:24]};
            if(load) begin
                first_sources<={usb,288'd0,adc};
                network_held<=network[24];
            end else begin
                first_sources<=first_sources>>24;
            end
        end
        assign ordinary_sample=phase<45 ? first_sources[23:0] :
            phase<117 ? link_delay[23:0] : network_held ? network_delay[23:0] : 24'd0;
    end else begin: parallel_sources
        reg [4319:0] sources;
        always @(posedge clk) begin
            if(phase==8) sources<={network,linked,usb,288'd0,adc};
            else if(ordinary) sources<=sources>>24;
        end
        assign ordinary_sample=sources[23:0];
    end endgenerate
    wire source_we=(ordinary && presence[0]) || (insert && process_valid[0]);
    wire configured,waiting,refused,busy,last,valid,partial,clip;
    wire [7:0] applied;
    wire [5:0] dest;
    wire signed [31:0] sum;
    wire signed [23:0] value;
    wire overflow;
    // Q5.27 -> signed PCM24. Provide an extra sign bit for the quantizer.
    round_sat #(33,4,24) pcm({sum[31],sum},value,overflow);
    betty_fabric #(184,14,180) matrix(clk,rst,wr && addr==16'h0900,wr && addr==16'h0901,
        wr && addr==16'h0902,data,apply_at,generation,source_we,src,
        {{4{sample[23]}},sample,4'b0},phase==244 && !tick,frame,
        configured,waiting,refused,applied,busy,last,valid,dest,sum,partial,clip,tick);
    reg issued;
    reg [13:0] written;
    // Register the rounded value before distributing it to fourteen buses.
    // Keep the last flag, clip status and destination on the same edge.
`ifdef BETTY_LIVE
    reg store,store_last,store_clip;
    reg [5:0] store_dest;
    reg [23:0] store_value;
    always @(posedge clk) begin
        store<=valid && !tick && !rst;
        store_last<=last && !tick && !rst;
        store_clip<=clip || overflow;
        store_dest<=dest;
        store_value<=value;
    end
`else
    wire store=valid,store_last=last,store_clip=clip || overflow;
    wire [5:0] store_dest=dest;
    wire [23:0] store_value=value;
`endif
    wire [13:0] updated=written | (14'b1<<store_dest);
    wire meter_ready;
    wire [15:0] meter_tag;
    wire [23:0] peak,rms;
    peak_rms meter(clk,rst,tick && complete,outputs[23:0],frame[15:0],
                   meter_ready,meter_tag,peak,rms);
    wire [31:0] meter_data,meter_published,meter_missed;
    wire bank_ready;
    // The captured DAC ordering is FLEX 1..12, Main L/R.
    wire [13:0] physical_clips={output_clips[1:0],output_clips[13:2] & ~inputs};
    meter_bank observer(clk,rst,tick && complete,frame,
        {dac,observed_wet,observed_eq,adc},
        {physical_clips,strip_clips & local_valid,eq_outside,12'd0},addr[7:0],
        meter_data,meter_published,meter_missed,bank_ready);
    reg meter_page;
    reg [31:0] local_word;
    assign status=meter_page ? meter_data : local_word;
    reg [15:0] snapshot;
    reg [23:0] held_peak,held_rms;
    always @(posedge clk) begin
        if(phase==8) begin
            presence<={{72{net_valid}},link_valid,{12{usb_valid}},12'd0,local_valid};
            src<=0;
        end else if(ordinary) begin
            presence<=presence>>1; src<=src+1'b1;
        end
        if(phase==230) begin
            processed<=wet;
            process_valid<=wet_valid;
            src<=12;
        end else if(insert) begin
            processed<=processed>>24; process_valid<=process_valid>>1; src<=src+1'b1;
        end
        if(rst) begin
            phase<=1023; high_water<=0; overruns<=0; uncaptured<=0; select_input<=4095; apply_at<=0; generation<=1;
            issued<=0; complete<=0; outputs<=0; written<=0; live<=0; active<=0;
            strip_clips<=0; output_clips<=0;
            error<=0; misses<=0; clips<=0; partials<=0;
            snapshot<=0; held_peak<=0; held_rms<=0;
        end else begin
            if(phase!=1023) phase<=phase+1'b1;
            if(wr && addr==1) select_input<=data[11:0];
            if(wr && addr==2) apply_at<=data;
            if(wr && addr==3) generation<=data[7:0];
            if(launch) begin
                active<=ready;
                live<=0;
            end else if(phase>2 && phase<230) live<=live | (done & active);
            if(launch) strip_clips<=0;
            else strip_clips<=strip_clips | clipped;
            if(|fault || refused) error<=1;
            if((valid && (clip || overflow)) || |clipped) clips<=clips+1'b1;
            if(valid && partial) partials<=partials+1'b1;
            if(store && store_dest<14 && issued) begin
                outputs[24*store_dest+:24]<=store_value;
                written<=updated;
                output_clips[store_dest]<=store_clip;
            end
            if(store_last && issued) begin
                if(phase<1023 && phase+1'b1>high_water) high_water<=phase+1'b1;
                complete<=&updated;
                issued<=0;
            end
            if(phase==244) issued<=1;
            if(tick) begin
                // Silence on a deadline miss and never publish a partial set.
                if(configured && !complete) misses<=misses+1'b1;
                if(busy) overruns<=overruns+1'b1;
                if(configured && phase!=1023 && phase<=244) uncaptured<=uncaptured+1'b1;
                issued<=0; complete<=0; written<=0;
                phase<=busy ? 1023 : 1;
            end
            if(meter_ready) begin
                snapshot<=meter_tag; held_peak<=peak; held_rms<=rms;
            end
        end
    end
    always @(posedge clk) begin
        meter_page<=addr[15:8]==3 && addr[7:6]!=3;
        case(addr[4:0])
            0: local_word<={applied,loaded,7'd0,error,busy,waiting,configured,complete};
            1: local_word<=misses;
            2: local_word<=clips;
            3: local_word<=partials;
            4: local_word<={16'd0,snapshot};
            5: local_word<={8'd0,held_peak};
            6: local_word<={8'd0,held_rms};
            7: local_word<={8'd0,pending,bank};
            8,9,10,11,12,13,14,15,16,17,18,19:
                local_word<={15'd0,gain[17*(addr[4:0]-8)+:17]};
            20: local_word<={22'd0,high_water};
            21: local_word<=overruns;
            22: local_word<=uncaptured;
            23: local_word<=meter_published;
            24: local_word<=meter_missed;
            25: local_word<={31'd0,bank_ready};
            default: local_word<=0;
        endcase
        if(addr[15:4]==12'h03c && addr[3:0]<12)
            local_word<={13'd0,detail[19*addr[3:0]+:19]};
    end
endmodule
