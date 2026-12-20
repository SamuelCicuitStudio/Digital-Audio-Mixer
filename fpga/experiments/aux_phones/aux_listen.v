// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Local listening study. A simulated supervisor supplies a short-lived mask.
// No hardware switch, jack identification or voltage measurement exists here.
module aux_listen #(parameter LEASE=128, GAP=4095) (
    input wire clk,rst,tick,wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    input wire started,stop,
    input wire [11:0] inputs,changed,held,
    input wire [287:0] pcm,
    output wire [287:0] playback,
    output reg [31:0] status
);
    reg [11:0] permit;
    reg [7:0] left;
    reg [11:0] gap;
    wire stalled=gap==GAP;
    wire [11:0] eligible=~(inputs | changed | held) & {12{started && !stop && !stalled}};
    wire renew=wr && addr==16'h0b10;
    wire [11:0] revoke={12{renew}} & (~data[11:0] | {12{|data[31:12]}});
    wire [11:0] valid=eligible & permit & ~revoke & {12{left!=0}};
    always @(posedge clk) begin
        if(rst || tick) gap<=0;
        else if(!stalled) gap<=gap+1'b1;
        if(rst || !started || stop || stalled) begin
            left<=0;
            permit<=0;
        end else if(renew) begin
            left<=LEASE;
            permit<=data[31:12]==0 ? data[11:0] & eligible : 0;
        end else begin
            permit<=permit & eligible;
            if(tick && left!=0) left<=left-1'b1;
        end
    end

    wire [383:0] reports;
    always @(posedge clk) begin
        status<=0;
        if(addr==16'h0b10) status<={12'd0,left,valid};
        else if(addr[15:4]==12'h0b0 && addr[3:0]<12)
            status<=reports[32*addr[3:0]+:32];
    end

    // A mode transition always lands muted. A second, explicit write under
    // fresh permission is required to pass headphone audio. The previous
    // line path is never selected as a consequence of a permission failure.
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: channel
        wire select=wr && addr==16'h0b00+i;
        reg [18:0] shadow;
        reg pending,phones,quiet;
        reg [16:0] target,gain;
        wire invalid=select && (|data[31:19] || data[16:0]>17'd65536);
        wire block=stop || !started || inputs[i] || changed[i] || stalled;
        wire lost=phones && !valid[i];
        wire silence=select && (data[18] || data[17]!=phones || invalid);
        wire [16:0] next=gain<target ?
            (target-gain>1024 ? gain+17'd1024 : target) :
            (gain-target>1024 ? gain-17'd1024 : target);
        always @(posedge clk) begin
            if(rst) begin
                phones<=0;
                quiet<=0;
                target<=0;
                gain<=0;
                shadow<=0;
                pending<=0;
            end else if(block || invalid) begin
                // Do not turn a blocked or interrupted transition into a
                // live line output. Preserve ordinary unconfigured lines.
                quiet<=quiet || phones || pending || select;
                gain<=0;
                pending<=0;
                target<=0;
            end else begin
                if(tick && phones && !quiet) gain<=next;
                if(tick && pending) begin
                    pending<=0;
                    target<=shadow[16:0];
                    phones<=shadow[17];
                    if(shadow[17]!=phones || shadow[18] || (shadow[17] && !valid[i])) begin
                        quiet<=1;
                        gain<=0;
                    end else quiet<=0;
                end
                if(lost || silence) begin
                    quiet<=1;
                    gain<=0;
                    if(lost) pending<=0;
                end
                if(select) begin
                    // Permission returning after a stale write cannot
                    // authorize that write. Require a fresh unmute.
                    shadow<={data[18] || data[17]!=phones ||
                             (data[17] && !valid[i]),data[17:0]};
                    pending<=1;
                end
            end
        end
        wire signed [23:0] sample=pcm[24*i+:24];
`ifdef BETTY_LIVE
        // This profile publishes at the next tick, hundreds of clocks after
        // the output lanes finish. Only PCM math may be pipelined.
        reg signed [23:0] source;
        reg signed [41:0] product;
        always @(posedge clk) begin
            source<=sample;
            product<=source*$signed({1'b0,gain});
        end
`else
        wire signed [41:0] product=sample*$signed({1'b0,gain});
`endif
        // Round the magnitude symmetrically. A fixed digital peak stop
        // bounds the study signal only. It is not an acoustic safety limit.
        wire [41:0] mag=product[41] ? -product : product;
        wire [41:0] rounded=(mag+42'd32768)>>16;
        wire [23:0] bounded=rounded>42'd4194304 ? 24'd4194304 : rounded[23:0];
`ifdef BETTY_LIVE
        reg [23:0] level,bound;
        reg negative;
        always @(posedge clk) begin
            bound<=bounded; negative<=product[41];
            level<=negative ? -bound : bound;
        end
`else
        wire [23:0] level=product[41] ? -bounded : bounded;
`endif
        assign playback[24*i+:24]=(quiet || silence || inputs[i] || stop || rst) ? 0 :
            !phones ? sample : (lost || block) ? 0 : level;
        assign reports[32*i+:32]={11'd0,pending,valid[i],quiet,phones,gain};
    end endgenerate
endmodule
