// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Version 1 shadow table. A swap request is bound to the next generation
// and an exact 32-bit frame within this epoch. Reset on epoch change.
module route_table #(parameter MAX_PASS=480, REQUIRED_ROWS=0, SOURCE_LIMIT=192) (
    input wire clk, rst, begin_cfg, write_cfg, commit,
    input wire [31:0] data, apply_at,
    input wire [7:0] generation,
    input wire start,
    input wire [31:0] frame,
    input wire read_bank,
    input wire [9:0] addr,
    output reg [26:0] job,
    output reg [6:0] buses,
    output reg bank, configured, pending, fault,
    output reg [7:0] applied,
    output reg [4:0] blend,
    output wire switch_now
);
    reg [26:0] jobs [0:2047];
    reg uploading, closed;
    reg [6:0] rows;
    reg [9:0] count;
    reg [11:0] cost;
    reg [31:0] digest, target;
    wire [31:0] late = frame-target;
    wire guarded = pending || blend!=16;
    assign switch_now = pending && late==0;
    wire invalid = data[31:27]!=0 || rows>=64 || count==1023 ||
                   (data[25:18]>=SOURCE_LIMIT && data[25:18]<192) ||
                   {1'b0,data[25:18]} >= (9'd192+rows);
    wire bad_end = !uploading || !closed || count==0 || data!=digest ||
                   generation!=applied+8'd1 || cost>MAX_PASS ||
                   (REQUIRED_ROWS!=0 && rows!=REQUIRED_ROWS) ||
                   (configured && rows!=buses);
    always @(posedge clk) begin
        job <= jobs[{read_bank,addr}];
        if (write_cfg && uploading && !guarded && !invalid && !commit && !begin_cfg)
            jobs[{~bank,count}] <= data[26:0];
        if (rst) begin
            uploading <= 0;
            pending <= 0;
            configured <= 0;
            bank <= 0;
            applied <= 0;
            blend <= 16;
            fault <= 0;
            buses <= 0;
        end else begin
            fault <= 0;
            if (begin_cfg || write_cfg || commit) begin
                if (guarded || (write_cfg && commit) || (begin_cfg && (write_cfg || commit))) begin
                    fault <= 1;
                    uploading <= 0;
                end else if (begin_cfg) begin
                    count <= 0;
                    rows <= 0;
                    uploading <= 1;
                    digest <= 32'h42545901;
                    closed <= 0;
                    cost <= 0;
                end else if (write_cfg && uploading && !invalid) begin
                    count <= count+1'b1;
                    rows <= rows+data[26];
                    cost <= cost+(data[26] ? 12'd8 : 12'd1);
                    digest <= {digest[26:0],digest[31:27]} ^ data;
                    closed <= data[26];
                end else if (commit && !bad_end) begin
                    target <= apply_at;
                    pending <= 1;
                    uploading <= 0;
                    if (!configured) buses <= rows;
                end else begin
                    fault <= 1;
                    uploading <= 0;
                end
            end
            if (start) begin
                if (switch_now) begin
                    pending <= 0;
                    bank <= ~bank;
                    configured <= 1;
                    applied <= applied+1'b1;
                    blend <= configured ? 1 : 16;
                end else if (pending && !late[31]) begin
                    pending <= 0;
                    fault <= 1;
                end else if (blend<16)
                    blend <= blend+1'b1;
            end
        end
    end
endmodule
