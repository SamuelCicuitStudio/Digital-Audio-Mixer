// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Decoded management mailbox. Profile fields and slot ownership are written
// while disconnected. Keep the local console running on topology faults.
module system_group #(parameter STREAM=0) (
    input wire clk,rst,tick,dispatch,join_group,heartbeat,
    input wire [63:0] now,tag,
    input wire wr,
    input wire [7:0] addr,
    input wire [31:0] data,
    output reg [31:0] status,
    input wire [11:0] local_valid,
    input wire [287:0] local_pcm,
    input wire network_valid,
    input wire [(STREAM ? 24 : 1728)-1:0] network_pcm,
    input wire [21:0] ingress,
    output wire [21:0] egress,
    output wire owner,
    output wire [71:0] present,
    output wire [(STREAM ? 24 : 1728)-1:0] aligned,
    input wire network_up,host_session
);
    reg [15:0] uid,preferred,requested;
    reg [2:0] count_a,count_b,slot_id;
    reg [95:0] neighbours_a,neighbours_b;
    reg [31:0] epoch,command_epoch,t1,t2,t3,t4;
    reg [63:0] start_sample,map_sample;
    reg [71:0] output_mask;
    reg [3:0] flags;
    reg signed [15:0] phase;
    wire [2:0] send_a,send_b,position,units;
    wire [95:0] path_a,path_b;
    wire [15:0] elected,active,propagation;
    wire ready,changed,fault,ack,reject,applied,staged,armed;
    wire running,holdover,strobe,stamp_fault;
    wire signed [15:0] phase_value;
    wire signed [9:0] trim;
    wire [31:0] losses,lost_a,lost_b,err_a,err_b;
    wire poll=wr && addr==20;
    wire arm=wr && addr==21;
    wire request=wr && addr==22;
    wire measure=wr && addr==23;
    wire stable=ready && join_group && slot_id<6;
    wire active_link=stable && running && active!=0;
    wire gateway_window,grant;
    wire [5:0] gateway_id;
    wire [31:0] gateway_errors;
    wire [21:0] control_tx,audio_tx;
    assign owner=!join_group || (!clear && grant);
    assign egress=gateway_window ? control_tx : audio_tx;
    line_map map(clk,rst,poll,uid,preferred,count_a,count_b,neighbours_a,neighbours_b,
                 send_a,send_b,path_a,path_b,position,units,elected,ready,changed,fault);
    map_lease lease(clk,rst,stable,tick,request,data[2:0],epoch,command_epoch,requested,
                 now,map_sample,active,ack,reject,applied,staged,armed);
    link_stamps stamps(clk,rst,measure,t1,t2,t3,t4,strobe,stamp_fault,phase_value,propagation);
    link_sync sync(clk,rst,stable,arm,tick,heartbeat,epoch,start_sample,now,
                  phase,running,holdover,trim,losses);
    // The lease updates applied and active on the same edge. A withdrawn
    // map already clears active_link, including on an epoch change.
    wire clear=rst || !active_link || applied;
`ifdef BETTY_CONTROL_PROOF
    reg [15:0] previous;
    always @(posedge clk) previous<=active;
    always @* assert(clear==(rst || !active_link || previous!=active));
`endif
    // Election results change while ready is low. Capture the comparison
    // before ready can rise. Forward a UID write on its actual write edge
    // so even a live reconfiguration cannot retain a stale grant.
    reg coordinator;
    wire [15:0] next_uid=(wr && addr==0) ? data[15:0] : uid;
    always @(posedge clk) begin
        if(rst) coordinator<=0;
        else coordinator<=(elected==next_uid);
    end
`ifdef BETTY_CONTROL_PROOF
    always @* assert(!ready || coordinator==(elected==uid));
`endif
    gateway #(1) election(clk,clear,tick,coordinator,network_up,host_session,
        count_a!=0,count_b!=0,slot_id,
        epoch,tag[31:0],active,ingress,control_tx,gateway_window,grant,gateway_id,gateway_errors);
    wire [71:0] east_valid,west_valid;
    wire east_ready,west_ready;
    // Both path instances suppress injection writes and launch on clear.
    // This keeps the synchronizer off the 72 per-slot data selectors.
    wire [71:0] insert_mask=(grant && network_valid) ? output_mask : 0;
`ifdef BETTY_CONTROL_PROOF
    wire old_owner=!join_group || (active_link && !clear && grant);
    always @* begin
        assert(owner==old_owner);
        assert(clear || insert_mask==((old_owner && network_valid) ? output_mask : 0));
    end
`endif
    // The line map settles before the map lease and aligned start.
    reg [2:0] reverse_rank;
    always @(posedge clk) reverse_rank<=units-position-1'b1;
    generate if(STREAM) begin: streamed
        wire [23:0] east,west;
        link_stream to_b(clk,clear,dispatch,epoch,tag,active,units,position,slot_id,
            local_valid,local_pcm,ingress[10] && !gateway_window,ingress[9],ingress[8],ingress[7:0],
            audio_tx[21],audio_tx[20],audio_tx[19],audio_tx[18:11],east_ready,east_valid,east,
            lost_a,err_a,insert_mask,network_pcm);
        link_stream to_a(clk,clear,dispatch,epoch,tag,active,units,reverse_rank,slot_id,
            local_valid,local_pcm,ingress[21] && !gateway_window,ingress[20],ingress[19],ingress[18:11],
            audio_tx[10],audio_tx[9],audio_tx[8],audio_tx[7:0],west_ready,west_valid,west,
            lost_b,err_b,insert_mask,network_pcm);
        assign aligned=east | west;
    end else begin: parallel_paths
    wire [1727:0] east,west;
    link_path #(12,1) to_b(clk,clear,dispatch,epoch,tag,active,units,position,slot_id,
        local_valid,local_pcm,ingress[10] && !gateway_window,ingress[9],ingress[8],ingress[7:0],
        audio_tx[21],audio_tx[20],audio_tx[19],audio_tx[18:11],east_ready,east_valid,east,
        lost_a,err_a,insert_mask,network_pcm);
    link_path #(12,1) to_a(clk,clear,dispatch,epoch,tag,active,units,reverse_rank,slot_id,
        local_valid,local_pcm,ingress[21] && !gateway_window,ingress[20],ingress[19],ingress[18:11],
        audio_tx[10],audio_tx[9],audio_tx[8],audio_tx[7:0],west_ready,west_valid,west,
        lost_b,err_b,insert_mask,network_pcm);
    assign aligned=east | west;
    end endgenerate
    assign present=active_link ? east_valid | west_valid : 0;

    always @(posedge clk) begin
        if(rst) begin
            uid<=1; preferred<=1; count_a<=0; count_b<=0; slot_id<=0;
            neighbours_a<=0; neighbours_b<=0; epoch<=0; command_epoch<=0;
            requested<=0; start_sample<=0; map_sample<=0; output_mask<=0;
            flags<=0; phase<=0;
        end else begin
            if(strobe) phase<=phase_value;
            if(!join_group) phase<=0;
            flags<=flags | {reject,ack,stamp_fault,applied};
            if(wr) case(addr)
                0: begin uid<=data[15:0]; preferred<=data[31:16]; end
                1: begin count_a<=data[2:0]; count_b<=data[6:4]; slot_id<=data[10:8]; end
                2: neighbours_a[31:0]<=data;
                3: neighbours_a[63:32]<=data;
                4: neighbours_a[95:64]<=data;
                5: neighbours_b[31:0]<=data;
                6: neighbours_b[63:32]<=data;
                7: neighbours_b[95:64]<=data;
                8: epoch<=data;
                9: command_epoch<=data;
                10: start_sample[31:0]<=data;
                11: start_sample[63:32]<=data;
                12: map_sample[31:0]<=data;
                13: map_sample[63:32]<=data;
                14: requested<=data[15:0];
                15: t1<=data;
                16: t2<=data;
                17: t3<=data;
                18: t4<=data;
                19: flags<=0;
                24: output_mask[31:0]<=data;
                25: output_mask[63:32]<=data;
                26: output_mask[71:64]<=data[7:0];
            endcase
        end
        case(addr)
            0: status<={elected,4'b0,send_b,send_a,units,position};
            1: status<={active,flags,2'b0,east_ready,west_ready,ready,fault,
                        running,holdover,staged,armed,active_link,owner};
            2: status<=path_a[31:0];
            3: status<=path_a[63:32];
            4: status<=path_a[95:64];
            5: status<=path_b[31:0];
            6: status<=path_b[63:32];
            7: status<=path_b[95:64];
            8: status<=losses;
            9: status<={propagation,phase};
            10: status<={{22{trim[9]}},trim};
            11: status<=lost_a;
            12: status<=lost_b;
            13: status<=err_a;
            14: status<=err_b;
            15: status<={23'b0,owner,host_session,network_up,gateway_id};
            16: status<=gateway_errors;
            default: status<=0;
        endcase
    end
endmodule
