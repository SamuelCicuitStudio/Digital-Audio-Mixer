// SPDX-License-Identifier: MIT
// Pre-filter for the live core's existing 0c00 lease. Invalid changes revoke
// the whole lease. Audio admission alone never energizes a socket.
module betty_pd_guard #(parameter CLOCKS=1250000)(
    input wire clk,rst,wr,
    input wire [15:0] addr,
    input wire [31:0] data,
    output wire [15:0] guarded_addr,
    output wire [31:0] guarded_data,
    output wire [31:0] limited_status
);
    wire [11:0] p48=data[11:0], aux=data[23:12];
    function [3:0] population;
        input [11:0] mask;
        integer k;
        begin
            population=0;
            for(k=0;k<12;k=k+1) population=population+mask[k];
        end
    endfunction
    reg [31:0] remaining;
    reg [31:0] limited_word;
    reg full;
    wire live=remaining!=0 && !rst;
    wire limited=live && !full;
    wire candidate=data[31:25]==7'h5c; // b8 local or b9 computer
    wire valid=!(|(aux & p48)) && population(aux|p48)<=4;
    wire change=live && (candidate==full ||
                     (limited && data[23:0]!=limited_word[23:0]));
    wire bad_aux=addr==16'h0b10 && limited &&
                  (|data[31:12] || |(data[11:0] & ~limited_word[23:12]));
    wire revoke=bad_aux || (addr==16'h0c00 &&
                  (change || (candidate && !valid) || !data));
    assign guarded_addr=revoke ? 16'h0c00 : addr;
    assign guarded_data=revoke ? 32'd0 : addr==16'h0c00 && candidate ?
                        (data[24] ? 32'hb7d00025 : 32'hb7d00005) : data;
    assign limited_status=limited ? limited_word : 0;
    always @(posedge clk) begin
        if(rst || (wr && revoke)) begin
            remaining<=0;
            limited_word<=0;
            full<=0;
        end else if(wr && addr==16'h0c00) begin
            remaining<=CLOCKS;
            limited_word<=candidate ? data : 0;
            full<=!candidate;
        end else if(remaining!=0) remaining<=remaining-1'b1;
    end
endmodule
