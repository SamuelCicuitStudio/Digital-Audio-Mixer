// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// GMII-style one-byte port. The bounded management mailbox accepts complete
// untagged Ethernet frames up to the configured per-profile byte budget.
module mac_tx #(parameter SIZE=114) (
    input wire clk,rst,
    input wire audio_ready,reserved,
    input wire [335:0] audio_header,
    input wire word_valid,
    input wire [7:0] word_address,
    input wire [15:0] word_data,
    input wire [15:0] ticks_left,
    input wire write,last,
    input wire [10:0] max_body,
    input wire [7:0] byte_in,
    output wire writable,take,
    output reg valid,
    output reg [7:0] data,
    output reg fault
);
    localparam IDLE=0,PREAMBLE=1,BODY=2,FCS=3,GAP=4;
    reg [2:0] state;
    reg [10:0] index;
    reg [7:0] control_ram [0:1513];
    reg [10:0] length;
    reg [7:0] control_byte;
    always @(posedge clk)
        control_byte<=control_ram[state==BODY && index<1513 ? index+11'd1 : 11'd0];
    reg queued,is_audio,discard;
    // One bank belongs to the frame on the wire. The checksum engine
    // fills the other bank, even if service drops and restarts mid-frame.
    // Only taking a complete audio packet swaps banks.
    reg [15:0] payload [0:511];
    reg write_bank;
    reg [15:0] read_word;
    reg [335:0] header;
    // The eight preamble/SFD clocks fill an unconditionally shifted byte
    // pipeline. Only take loads the packet snapshot. No mailbox admission
    // or BODY enable needs to fan out across all 336 header registers.
    reg [63:0] header_pipe;
    localparam [10:0] PENULTIMATE=SIZE-2;
    wire [10:0] remaining=PENULTIMATE-index;
    wire [7:0] prefetch=remaining[8:1];
    always @(posedge clk) begin
        if(word_valid) payload[{write_bank,word_address}]<=word_data;
        read_word<=payload[{~write_bank,prefetch}];
        if(rst) write_bank<=0;
        else if(take) write_bank<=~write_bank;
    end
    wire [7:0] audio_byte=index<42 ? header_pipe[63:56] :
        (index[0] ? read_word[7:0] : read_word[15:8]);
    reg [31:0] crc;
    wire [7:0] current=is_audio ? audio_byte : control_byte;
    wire [31:0] next;
    crc32_byte update(crc,current,next);
    assign writable=!queued;
    assign take=state==IDLE && audio_ready;
    always @(posedge clk) begin
        header <= take ? audio_header : header << 8;
        header_pipe <= {header_pipe[55:0], header[335:328]};
    end
    wire allow=queued && !reserved && ticks_left>length+16'd25;
    always @(posedge clk) begin
        if(write && writable && !discard && length<1514) control_ram[length]<=byte_in;
        if(rst) begin
            valid<=0; state<=IDLE; queued<=0; length<=0; fault<=0;
            discard<=0; index<=0;
        end else begin
            valid<=0;
            fault<=write && !writable;
            if(write && writable) begin
                if(discard) discard<=!last;
                else if((length+11'd1>=max_body && !last) || length>=max_body ||
                        length>=1514 || (last && length<59)) begin
                    length<=0;
                    discard<=!last;
                    fault<=1;
                end else begin
                    length<=length+1'b1;
                    if(last) queued<=1;
                end
            end
            case(state)
                IDLE: if(take || allow) begin
                    is_audio<=take; state<=PREAMBLE; index<=0;
                end
                PREAMBLE: begin
                    valid<=1;
                    data<=index==7 ? 8'hd5 : 8'h55;
                    index<=index+1'b1;
                    if(index==7) begin state<=BODY; index<=0; crc<=32'hffffffff; end
                end
                BODY: begin
                    valid<=1; data<=current;
                    crc<=next;
                    index<=index+1'b1;
                    if(index+1'b1==(is_audio ? SIZE : length)) begin
                        state<=FCS; index<=0;
                        if(!is_audio) begin queued<=0; length<=0; end
                    end
                end
                FCS: begin
                    valid<=1; data<=~crc[7:0]; crc<=crc>>8;
                    index<=index+1'b1;
                    if(index==3) begin state<=GAP; index<=0; end
                end
                GAP: begin
                    index<=index+1'b1;
                    if(index==11) state<=IDLE;
                end
                default: state<=IDLE;
            endcase
        end
    end
endmodule
