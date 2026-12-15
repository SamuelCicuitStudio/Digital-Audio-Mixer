// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
// The two receiver acceptance probes are testbench connections to existing
// link_path instances. No second decoder, edits to the routed job or PHY.
module tb_main_line;
    reg clk,rst,tick,wet_start,permit;
    reg [2:0] units,owner;
    reg [63:0] sample;
    reg [31:0] epoch;
    reg [15:0] generation,scene;
    reg [11:0] enabled [0:5],wet_valid [0:5],raw_mask [0:5];
    reg [287:0] wet [0:5],raw [0:5];
    reg [215:0] pan_l [0:5],pan_r [0:5];
    reg [11:0] read_mask,read_valid,read_raw;
    reg [287:0] read_samples,read_input;
    reg [215:0] read_l,read_r;
    reg [71:0] host_mask;
    reg [1727:0] host_pcm;
    reg [2:0] gateway;
    reg [2599:0] replacement;
    reg [3:0] disturb;
    reg [2:0] target;
    wire [10:0] to_a [0:5],to_b [0:5];
    wire [49:0] result [0:5];
    wire [1799:0] aligned [0:5];
    wire [1:0] ready [0:5];
    reg [2599:0] east [0:5],west [0:5];
    integer fi,fo,frames,words,t,j,period,first_frame,control;
    always #4 clk=~clk;
    genvar g;
    generate for(g=0;g<6;g=g+1) begin: box
        localparam [2:0] HERE=g;
        // Deliberately reverse the raw-slot map. Physical position and
        // logical I/O block are independent.
        localparam [2:0] BLOCK=5-g;
        wire [2:0] reverse_rank=units-HERE-1'b1;
        wire clear=rst || g>=units;
        wire [10:0] a,b,a_tx,b_tx;
        wire [10:0] prior=to_b[g==0 ? 0 : g-1];
        wire [10:0] next_node=to_a[g==5 ? 5 : g+1];
        wire [10:0] from_a=(g==0 || (disturb==1 && g==target)) ? 11'd0 :
            disturb==2 && g==target ? {prior[10:8],replacement[2599:2592]} : prior;
        wire [10:0] from_b=(g+1>=units || (disturb==3 && g==target)) ? 11'd0 :
            disturb==4 && g==target ? {next_node[10:8],replacement[2599:2592]} : next_node;
        wire [71:0] ma,mb;
        wire [1727:0] xa,xb;
        wire [71:0] inject=gateway==HERE ? host_mask : 72'd0;
        link_path #(12,1) e(clk,clear,tick,epoch,sample,generation,units,HERE,BLOCK,
            raw_mask[g],raw[g],a[10],a[9],a[8],a[7:0],b_tx[10],b_tx[9],b_tx[8],b_tx[7:0],
            ready[g][0],ma,xa,,,inject,host_pcm);
        link_path #(12,1) w(clk,clear,tick,epoch,sample,generation,units,reverse_rank,BLOCK,
            raw_mask[g],raw[g],b[10],b[9],b[8],b[7:0],a_tx[10],a_tx[9],a_tx[8],a_tx[7:0],
            ready[g][1],mb,xb,,,inject,host_pcm);
        assign aligned[g]={ma | mb,xa | xb};
        main_node dut(clk,clear,tick,permit,sample,epoch,generation,scene,units,HERE,owner,
            wet_start,enabled[g],wet_valid[g],wet[g],pan_l[g],pan_r[g],
            from_a,from_b,a_tx,b_tx,e.accepted,w.accepted,a,b,to_a[g],to_b[g],
            result[g][49],result[g][48],result[g][47:24],result[g][23:0]);
    end endgenerate

    initial begin
        clk=0; tick=0; rst=1; permit=1; wet_start=0; units=0; frames=0;
        fi=$fopen("stim.txt","r");
        fo=$fopen("trace.txt","w");
        if(fi==0 || fo==0) begin $display("FAIL files"); $finish; end
        repeat(3) @(negedge clk);
        words=$fscanf(fi,"%d",first_frame);
        while(words==1) begin
            words=$fscanf(fi,"%d %d %d %h %h %h %h %d %h %h %d %d %h %d",
                period,units,owner,sample,epoch,generation,scene,gateway,host_mask,host_pcm,
                disturb,target,replacement,control);
            if(words!=14) begin $display("FAIL header %d",frames); $finish; end
            for(j=0;j<units;j=j+1) begin
                // Read scalars before indexing the array. Direct writes to
                // variable-indexed fscanf destinations differ across simulators.
                words=$fscanf(fi,"%h %h %h %h %h %h %h",read_mask,read_valid,
                    read_samples,read_l,read_r,read_raw,read_input);
                enabled[j]=read_mask; wet_valid[j]=read_valid; wet[j]=read_samples;
                pan_l[j]=read_l; pan_r[j]=read_r; raw_mask[j]=read_raw; raw[j]=read_input;
                if(words!=7) begin $display("FAIL unit"); $finish; end
            end
            if(first_frame!=0) begin
                rst=1; permit=1;
                repeat(3) @(negedge clk);
                rst=0;
            end
            // Give the HOST=1 prefetch logic two clocks before dispatch.
            repeat(2) @(negedge clk);
            for(t=0;t<period-2;t=t+1) begin
                tick=t==0;
                wet_start=t==230 || (control==2 && t==250);
                if(control==1 && t==4) permit=0;
                @(negedge clk);
                for(j=0;j<units;j=j+1) begin
                    if(t==7) $fwrite(fo,"%013h\n",result[j]);
                    else if(result[j]!==0) begin
                        $display("FAIL stray PA output frame=%d cycle=%d unit=%d",frames,t,j);
                        $finish;
                    end
                    if(t==0) $fwrite(fo,"%h %0450h\n",ready[j],aligned[j]);
                    if(to_a[j][10:8]!=={t>=1 && t<=325,t==1,t==325} ||
                       to_b[j][10:8]!=={t>=1 && t<=325,t==1,t==325}) begin
                        $display("FAIL framing %d %d %d",frames,j,t); $finish;
                    end
                    if(to_a[j][10]) begin
                        east[j]={east[j][2591:0],to_b[j][7:0]};
                        west[j]={west[j][2591:0],to_a[j][7:0]};
                    end
                    if(t==325) $fwrite(fo,"%0650h\n%0650h\n",east[j],west[j]);
                end
                if(t>=2 && t<=325 && disturb!=0)
                    replacement={replacement[2591:0],8'd0};
            end
            frames=frames+1;
            words=$fscanf(fi,"%d",first_frame);
        end
        $fclose(fi); $fclose(fo);
        $display("PASS %0d dispatches",frames);
        $finish;
    end
endmodule
