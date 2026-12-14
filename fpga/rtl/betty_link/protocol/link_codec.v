// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// A fixed map per build. Directional sequence is the low word of sample ID.
// All fields are big endian except validity, whose slot 0 is bit 0 of byte 0.
module link_tx #(parameter N=72) (
    input wire clk,rst,start,
    input wire [31:0] epoch,
    input wire [63:0] sample,
    input wire [15:0] generation,
    input wire [N-1:0] present,
    input wire [N*24-1:0] pcm,
    output reg valid,
    output wire first,last,
    output wire [7:0] data,
    output reg overrun
);
    localparam M=(N+7)/8;
    localparam BODY=24+M+4*N;
    localparam [15:0] COUNT=N;
    wire [8*M-1:0] mask=present;
    wire [8*M-1:0] bitmap;
    wire [32*N-1:0] payload;
    reg [8*BODY-1:0] shifter;
    reg [10:0] index;
    reg [31:0] crc;
    wire [31:0] next;
    assign first=valid && index==0;
    assign last=valid && index==BODY+3;
    assign data=index<BODY ? shifter[8*BODY-1-:8] : ~crc[31:24];
    crc32_byte fold(crc,data,next);
    genvar i;
    generate
        for(i=0;i<M;i=i+1) begin: validity
            assign bitmap[8*(M-i)-1-:8]=mask[8*i+:8];
        end
        for(i=0;i<N;i=i+1) begin: slot
            assign payload[32*(N-i)-1-:32]=present[i] ? {pcm[24*i+:24],8'b0} : 0;
        end
    endgenerate
    always @(posedge clk) begin
        if(rst) begin
            valid<=0; index<=0; overrun<=0;
        end else begin
            overrun<=start && valid;
            if(start && !valid) begin
                valid<=1;
                index<=0;
                shifter<={32'h42540101,epoch,sample[31:0],sample,generation,COUNT,bitmap,payload};
                crc<=32'hffffffff;
            end else if(valid) begin
                shifter<=shifter<<8;
                index<=index+1'b1;
                crc<=index<BODY ? next : crc<<8;
                if(last) valid<=0;
            end
        end
    end
endmodule

module link_rx #(parameter N=72) (
    input wire clk,rst,window,
    input wire [31:0] epoch,
    input wire [63:0] expected,
    input wire [15:0] generation,
    input wire valid,first,last,
    input wire [7:0] data,
    output reg accepted, rejected,
    output wire [N-1:0] present,
    output wire [N*24-1:0] pcm
);
    localparam M=(N+7)/8;
    localparam BODY=24+M+4*N;
    localparam [15:0] COUNT=N;
    reg [8*BODY-1:0] received;
    reg [191:0] header;
    reg [10:0] index;
    reg [31:0] crc;
    reg [23:0] check;
    reg collecting,locked,verifying,crc_ok;
    wire [31:0] next;
    wire [8*M-1:0] mask;
    wire [N-1:0] illegal;
    // Keep speculative traffic out of the slot decoders and forwarding logic.
    wire [8*BODY-1:0] snapshot=(verifying || locked) ? received : 0;
    wire invalid_header=snapshot[8*BODY-1-:192]!=header;
    wire bad=(mask>>N)!=0 || |illegal || invalid_header;
    crc32_byte fold(first ? 32'hffffffff : crc,data,next);
    assign present=mask[N-1:0];
    genvar i;
    generate
        for(i=0;i<M;i=i+1) begin: validity
            assign mask[8*i+:8]=snapshot[32*N+8*(M-i)-1-:8];
        end
        for(i=0;i<N;i=i+1) begin: slot
            wire [31:0] word_value=snapshot[32*(N-i)-1-:32];
            assign pcm[24*i+:24]=word_value[31:8];
            assign illegal[i]=(word_value[7:0]!=0) || (!mask[i] && word_value[31:8]!=0);
        end
    endgenerate
    always @(posedge clk) begin
        if(rst || window) begin
            header<={32'h42540101,epoch,expected[31:0],expected,generation,COUNT};
            collecting<=0; locked<=0; verifying<=0;
            accepted<=0; rejected<=0; index<=0;
        end else begin
            accepted<=0; rejected<=0; verifying<=0;
            if(verifying) begin
                accepted<=crc_ok && !bad;
                locked<=crc_ok && !bad;
                rejected<=!crc_ok || bad;
            end else if(valid) begin
                if(locked) rejected<=first;
                else if(first && !last) begin
                    rejected<=collecting;
                    collecting<=1;
                    index<=1;
                    received<={{8*(BODY-1){1'b0}},data};
                    crc<=next;
                end else if(!collecting || last!=(index==BODY+3)) begin
                    rejected<=collecting || first;
                    collecting<=0;
                end else begin
                    index<=index+1'b1;
                    if(index<BODY) begin
                        received<={received[8*BODY-9:0],data};
                        crc<=next;
                    end else check<={check[15:0],data};
                    if(last) begin
                        collecting<=0;
                        verifying<=1;
                        crc_ok<={check,data}==~crc;
                    end
                end
            end else if(collecting) begin
                rejected<=1;
                collecting<=0;
            end
        end
    end
endmodule
