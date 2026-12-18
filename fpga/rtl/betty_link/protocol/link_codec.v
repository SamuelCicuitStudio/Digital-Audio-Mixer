// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// A fixed map per build. Directional sequence is the low word of sample ID.
// All fields are big endian except validity, whose slot 0 is bit 0 of byte 0.
module link_tx #(parameter N=72, STREAM=0) (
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
    // Only store the three PCM bytes. The fourth byte still occupies
    // a wire cycle and participates in the CRC on both ends.
    localparam STORED=24+M+3*N;
    wire [24*N-1:0] payload;
    reg [8*STORED-1:0] shifter;
    reg [10:0] index;
    reg [31:0] crc;
    wire [31:0] next;
    assign first=valid && index==0;
    assign last=valid && index==BODY+3;
    localparam [1:0] PAD=(M+3)%4;
    wire pad=index>=24+M && index[1:0]==PAD;
    wire [7:0] body_byte;
    assign data=index<BODY ? body_byte : ~crc[31:24];
    crc32_byte fold(crc,data,next);
    genvar i;
    generate
        for(i=0;i<M;i=i+1) begin: validity
            assign bitmap[8*(M-i)-1-:8]=mask[8*i+:8];
        end
        if(STREAM) begin: serial_slots
            // The integrated path supplies one already-qualified word per
            // clock starting at index 1. Slot 0 goes on the wire at 33.
            reg [23:0] words [0:127];
            reg [23:0] outgoing;
            wire [10:0] offset=index-11'd33;
            wire [10:0] ahead=offset+1'b1;
            always @(posedge clk) begin
                if(valid && index>=1 && index<=72)
                    words[index[6:0]-1'b1]<=pcm[23:0];
                outgoing<=words[ahead[8:2]];
            end
            assign payload=0;
            assign body_byte=index<33 ? shifter[8*STORED-1-:8] :
                offset[1:0]==0 ? outgoing[23:16] :
                offset[1:0]==1 ? outgoing[15:8] :
                offset[1:0]==2 ? outgoing[7:0] : 0;
        end else begin: parallel_slots
            for(i=0;i<N;i=i+1) begin: slot
                assign payload[24*(N-i)-1-:24]=present[i] ? pcm[24*i+:24] : 0;
            end
            assign body_byte=pad ? 8'd0 : shifter[8*STORED-1-:8];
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
                if(!pad) shifter<=shifter<<8;
                index<=index+1'b1;
                crc<=index<BODY ? next : crc<<8;
                if(last) valid<=0;
            end
        end
    end
endmodule

// Integrated 72-slot receiver. A new window starts reading slot k on
// clock 1+k. Its earliest replacement arrives on clock 36+4*k, so a
// single independent read/write RAM suffices even with consecutive frames.
module link_stream_rx (
    input wire clk,rst,window,
    input wire [31:0] epoch,
    input wire [63:0] expected,
    input wire [15:0] generation,
    input wire valid,first,last,
    input wire [7:0] data,
    output reg accepted,rejected,
    output wire [71:0] present,
    input wire [6:0] read_slot,
    output reg [23:0] pcm
);
    reg [23:0] words [0:127];
    reg [263:0] prefix;
    reg [191:0] header;
    reg [8:0] index;
    reg [31:0] crc;
    reg [23:0] shift;
    reg collecting,locked,verifying,crc_ok,bad;
    wire [31:0] next;
    wire [8:0] offset=index-9'd33;
    wire [71:0] mask;
    genvar i;
    generate for(i=0;i<9;i=i+1) begin: validity
        assign mask[8*i+:8]=prefix[71-8*i-:8];
    end endgenerate
    assign present=locked ? mask : 0;
    crc32_byte fold(first ? 32'hffffffff : crc,data,next);
    wire correct=crc_ok && !bad && prefix[263:72]==header;
    always @(posedge clk) begin
        pcm<=words[read_slot];
        if(!rst && !window && collecting && valid && !first && !last &&
           index>=33 && index<321 && offset[1:0]==2)
            words[offset[8:2]]<={shift[15:0],data};
        accepted<=0;
        rejected<=0;
        verifying<=0;
        if(rst || window) begin
            header<={32'h42540101,epoch,expected[31:0],expected,generation,16'd72};
            collecting<=0; locked<=0; index<=0;
        end else if(verifying) begin
            accepted<=correct; locked<=correct; rejected<=!correct;
        end else if(valid) begin
            if(locked) rejected<=first;
            else if(first && !last) begin
                rejected<=collecting;
                collecting<=1; index<=1; bad<=0;
                prefix<={prefix[255:0],data};
                crc<=next;
            end else if(!collecting || last!=(index==324)) begin
                rejected<=collecting || first;
                collecting<=0;
            end else begin
                index<=index+1'b1;
                shift<={shift[15:0],data};
                if(index<321) crc<=next;
                if(index<33) prefix<={prefix[255:0],data};
                else if(index<321 && offset[1:0]==3)
                    bad<=bad || data!=0 || (!mask[offset[8:2]] && shift!=0);
                if(last) begin
                    collecting<=0; verifying<=1; crc_ok<={shift,data}==~crc;
                end
            end
        end else if(collecting) begin
            rejected<=1; collecting<=0;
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
    localparam STORED=24+M+3*N;
    reg [8*STORED-1:0] received;
    reg [191:0] header;
    reg [10:0] index;
    reg [31:0] crc;
    reg [23:0] check;
    reg collecting,locked,verifying,crc_ok;
    wire [31:0] next;
    wire [8*M-1:0] mask;
    wire [N-1:0] illegal;
    // Keep speculative traffic out of the slot decoders and forwarding logic.
    wire [8*STORED-1:0] snapshot=(verifying || locked) ? received : 0;
    localparam [1:0] PAD=(M+3)%4;
    wire pad=index>=24+M && index[1:0]==PAD;
    reg bad_padding;
    wire invalid_header=snapshot[8*STORED-1-:192]!=header;
    wire bad=(mask>>N)!=0 || |illegal || invalid_header || bad_padding;
    crc32_byte fold(first ? 32'hffffffff : crc,data,next);
    assign present=mask[N-1:0];
    genvar i;
    generate
        for(i=0;i<M;i=i+1) begin: validity
            assign mask[8*i+:8]=snapshot[24*N+8*(M-i)-1-:8];
        end
        for(i=0;i<N;i=i+1) begin: slot
            wire [23:0] word_value=snapshot[24*(N-i)-1-:24];
            assign pcm[24*i+:24]=word_value;
            assign illegal[i]=!mask[i] && word_value!=0;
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
                    // Verification requires exactly BODY consecutive bytes.
                    // Each new frame shifts out every prior byte before use.
                    received<={received[8*STORED-9:0],data};
                    bad_padding<=0;
                    crc<=next;
                end else if(!collecting || last!=(index==BODY+3)) begin
                    rejected<=collecting || first;
                    collecting<=0;
                end else begin
                    index<=index+1'b1;
                    if(index<BODY) begin
                        if(pad) bad_padding<=bad_padding || data!=0;
                        else received<={received[8*STORED-9:0],data};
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
