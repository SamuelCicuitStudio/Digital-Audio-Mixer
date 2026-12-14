// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One sparse mixer. Load the current frame while idle, then pulse start.
// A missing write is zero. Reads of buses are restricted to earlier rows.
module betty_fabric #(parameter MAX_PASS=480, REQUIRED_ROWS=0, SOURCE_LIMIT=192) (
    input wire clk, rst, begin_cfg, write_cfg, commit,
    input wire [31:0] data, apply_at,
    input wire [7:0] generation,
    input wire source_we,
    input wire [7:0] source_id,
    input wire signed [31:0] source_value,
    input wire start,
    input wire [31:0] frame,
    output wire configured, pending, fault,
    output wire [7:0] applied,
    output reg busy, done, out_valid,
    output reg [5:0] destination,
    output reg signed [31:0] result,
    output reg partial, clip,
    input wire load_boundary
);
    reg [32:0] samples [0:255];
    reg [191:0] present;
    reg [33:0] previous [0:63];
    reg [9:0] pc;
    reg [5:0] dest;
    reg old_pass, running, draining, fetched, read_ok, missing, last;
    reg signed [17:0] gain;
    reg [32:0] sample;
    wire [26:0] job;
    wire [7:0] src = job[25:18];
    wire [6:0] rows;
    wire [4:0] blend;
    wire bank, switch_now, bad_config;
    wire launch = start && !busy && !source_we;
    wire store = source_we && !busy && source_id<192 && !start;
    reg bad_frame;
    assign fault = bad_frame || bad_config;
    wire fetch = running && !draining && !(fetched && job[26]);
    route_table #(MAX_PASS,REQUIRED_ROWS,SOURCE_LIMIT) table_mem(clk,rst,begin_cfg,write_cfg,commit,data,apply_at,
        generation,launch,frame,bank^old_pass,pc,job,rows,bank,configured,pending,
        bad_config,applied,blend,switch_now);

    wire emit, degraded, saturated;
    wire signed [31:0] mixed;
    bus_mac lane(clk,rst,read_ok,last,missing,sample[32],sample[31:0],gain,
                 emit,degraded,saturated,mixed);
    wire last_row = {1'b0,dest}+1'b1==rows;
    wire final_row = emit && last_row && !old_pass;
    wire [7:0] write_id = emit ? {2'b11,dest} : source_id;
    wire [32:0] payload = emit ? {degraded,mixed} : {1'b0,source_value};
    // The address settles at least eight clocks before the next emit.
    // Register the block RAM output separately ahead of the fade DSPs.
    reg [33:0] prior,read_previous;
    reg signed [37:0] a,b;
    reg signed [38:0] total;
    reg [5:0] dest1,dest2;
    reg [1:0] output_pipe, end_pipe, loss_pipe, clip_pipe;
    wire signed [31:0] rounded;
    wire overflow;
    round_sat #(39,4,32) fade(total,rounded,overflow);
    always @(posedge clk) begin
        if (!rst && (emit || store)) samples[write_id] <= payload;
        sample <= samples[src];
        missing <= src<192 && !present[src];
        gain <= job[17:0];
        last <= job[26];
        if (emit && old_pass) previous[dest] <= {degraded,saturated,mixed};
        read_previous <= previous[dest];
        prior <= read_previous;
        a <= mixed * $signed({1'b0,blend});
        b <= blend==16 ? 0 : $signed(prior[31:0]) * $signed({1'b0,5'd16-blend});
        total <= a+b;
        dest1 <= dest;
        dest2 <= dest1;
        destination <= dest2;
        result <= rounded;
        loss_pipe <= {loss_pipe[0],degraded || (blend!=16 && prior[33])};
        clip_pipe <= {clip_pipe[0],saturated || (blend!=16 && prior[32])};
        partial <= loss_pipe[1];
        clip <= clip_pipe[1] || overflow;
        if (rst) begin
            busy <= 0;
            bad_frame <= 0;
            present <= 0;
            running <= 0;
            draining <= 0;
            fetched <= 0;
            read_ok <= 0;
            done <= 0;
            out_valid <= 0;
            output_pipe <= 0;
            end_pipe <= 0;
        end else begin
            bad_frame <= (start && !launch) || (source_we && !store);
            output_pipe <= {output_pipe[0],emit && !old_pass};
            end_pipe <= {end_pipe[0],final_row};
            out_valid <= output_pipe[1];
            done <= end_pipe[1];
            if (end_pipe[1]) busy <= 0;
            // A premature tick can abort loading before any bus runs.
            // Preserve the active pass if busy, including its second graph.
            if (load_boundary && !busy) present <= 0;
            else if (store) present[source_id] <= 1;
            fetched <= fetch;
            read_ok <= fetched;
            if (fetch) pc <= pc+1'b1;
            if (fetched && job[26]) draining <= 1;
            if (launch) begin
                if (configured || switch_now) begin
                    busy <= 1;
                    running <= 1;
                    draining <= 0;
                    pc <= 0;
                    dest <= 0;
                    old_pass <= configured && (switch_now || blend<15);
                end else begin
                    present <= 0;
                    bad_frame <= 1;
                end
            end
            if (emit) begin
                draining <= 0;
                dest <= dest+1'b1;
                if (last_row) begin
                    dest <= 0;
                    pc <= 0;
                    old_pass <= 0;
                    if (!old_pass) begin
                        running <= 0;
                        present <= 0;
                    end
                end
            end
        end
    end
endmodule
