// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// One byte per cycle from an external full-duplex PHY adapter. The checked
// payload becomes visible only after FCS, IPv4 and UDP validation.
module mac_rx #(parameter N=12, STREAM=0) (
    input wire clk,rst,valid,
    input wire [7:0] data,
    input wire [47:0] device_mac,peer_mac,
    input wire [31:0] device_ip,peer_ip,generation,
    input wire [7:0] rate,
    input wire consume,
    output wire management,last,
    output wire [7:0] head,
    output reg audio,malformed,refused,
    output reg [63:0] tag,
    output wire [(STREAM ? 40 : 24*N)-1:0] pcm,
    input wire permit_audio
);
    localparam SIZE=66+4*N;
    localparam [15:0] UDP_LEN=32+4*N;
    localparam [15:0] IP_LEN=52+4*N;
    localparam [7:0] CHANNELS=N;
    localparam [15:0] PORT=40112;
    reg [7:0] control_ram [0:1513];
    reg [10:0] length,rd;
    reg blocked,queued,running,invalid;
    reg [11:0] pos;
    reg [7:0] high;
    reg [15:0] kind,dest_port;
    reg [7:0] protocol;
    reg [31:0] crc;
    reg [23:0] ip_sum,udp_sum;
    reg [17:0] ip_check,udp_check;
    localparam BYTES=STREAM ? 66 : SIZE;
    reg [BYTES*8-1:0] frame;
    reg [1:0] check;
    reg layer_ok,for_audio;
    // A new lease cannot inherit an in-flight packet. Keep the permission
    // for the frame under check separate from that of a subsequent frame.
    // Management remains available even while audio is disabled.
    reg frame_allowed,check_allowed;
    always @(posedge clk) begin
        if(rst || !permit_audio) begin
            frame_allowed<=0;
            check_allowed<=0;
        end else begin
            if(valid && !running) frame_allowed<=1;
            if(!valid && running) check_allowed<=frame_allowed;
        end
    end
    wire [31:0] next;
    crc32_byte update(crc,data,next);
    wire [15:0] word_value={high,data};
    wire [11:0] offset=pos-12'd8;
    assign management=queued;
    assign last=queued && rd+1'b1==length;
    // Preload byte zero before publication. A consume advances the
    // synchronous RAM on that edge, including back-to-back reads.
    reg [7:0] control_byte;
    always @(posedge clk)
        control_byte<=control_ram[queued && !last && consume ? rd+11'd1 :
                                   queued ? rd : 11'd0];
    assign head=control_byte;
    wire [527:0] header=frame[BYTES*8-1-:528];
    wire [63:0] sample=header[95:32];
    wire bad_pad;
    // Strict laboratory profile: IPv4, no options, DF and UDP checksum required.
    wire wrong=header[527:384]!={device_mac,peer_mac,16'h0800,16'h4500,IP_LEN} ||
        header[367:352]!=16'h4000 || !header[351:344] || header[343:336]!=17 ||
        header[319:208]!={peer_ip,device_ip,PORT,PORT,UDP_LEN} || !header[207:192] ||
        header[191:96]!={32'h42500102,generation,sample[31:0]} ||
        header[31:0]!={rate,CHANNELS,16'd1} || bad_pad;
    wire sum_ok=ip_check[15:0]+ip_check[17:16]==16'hffff &&
                udp_check[15:0]+udp_check[17:16]==16'hffff;
    genvar j;
    generate if(STREAM) begin: staging
        // Only speculative writes reach the queue here. The audio pulse
        // below commits the entire inactive bank after all checks pass.
        reg [23:0] word_reg;
        reg nonzero;
        reg [39:0] item;
        wire [11:0] payload_pos=offset-12'd66;
        always @(posedge clk) begin
            item<=0;
            if(valid && !running) nonzero<=0;
            if(valid && running && offset>=66 && offset<SIZE) begin
                word_reg<={word_reg[15:0],data};
                if(payload_pos[1:0]==3) begin
                    nonzero<=nonzero || data!=0;
                    item<={frame_allowed && permit_audio && !rst,
                           sample[7:0],payload_pos[8:2],word_reg};
                end
            end
        end
        assign pcm=item;
        assign bad_pad=nonzero;
    end else begin: parallel_words
        wire [N-1:0] padding;
        reg [24*N-1:0] decoded;
        for(j=0;j<N;j=j+1) begin: channel
            assign padding[j]=|frame[32*(N-j)-32+:8];
            always @(posedge clk)
                if(!rst && check==2 && layer_ok && for_audio)
                    decoded[24*j+:24]<=frame[32*(N-j)-1-:24];
        end
        assign pcm=decoded;
        assign bad_pad=|padding;
    end endgenerate
    always @(posedge clk) begin
        if(valid && running && offset<1514 && !blocked)
            control_ram[offset[10:0]]<=data;
        if(rst) begin
            pos<=0; running<=0; queued<=0; length<=0; rd<=0;
            audio<=0; malformed<=0; refused<=0; check<=0;
        end else begin
            audio<=0; malformed<=0; refused<=0;
            if(queued && consume) begin
                rd<=rd+1'b1;
                if(last) begin queued<=0; rd<=0; end
            end
            if(valid && !running) begin
                pos<=1; running<=1; blocked<=queued;
                invalid<=data!=8'h55;
                crc<=32'hffffffff;
                ip_sum<=0; udp_sum<=24'd17+UDP_LEN;
            end else if(valid) begin
                if(pos==4095) invalid<=1;
                else pos<=pos+1'b1;
                if(pos<8) begin
                    if(data!=(pos==7 ? 8'hd5 : 8'h55)) invalid<=1;
                end else begin
                    crc<=next;
                    if(offset<BYTES) frame<={frame[8*BYTES-9:0],data};
                    if(offset==23) protocol<=data;
                    if(!pos[0]) high<=data;
                    else begin
                        if(offset==13) kind<=word_value;
                        if(offset==37) dest_port<=word_value;
                        if(offset>=14 && offset<34) ip_sum<=ip_sum+word_value;
                        if(offset>=26 && offset<SIZE) udp_sum<=udp_sum+word_value;
                    end
                end
            end else if(running) begin
                running<=0;
                if(invalid || pos<72 || pos>1526 || crc!=32'hdebb20e3) malformed<=1;
                else if(kind==16'h0800 && protocol==17 && dest_port==PORT) begin
                    if(pos!=SIZE+12) malformed<=1;
                    else begin
                        check<=1;
                        ip_check<=ip_sum[15:0]+ip_sum[23:16];
                        udp_check<=udp_sum[15:0]+udp_sum[23:16];
                    end
                end else if(blocked) refused<=1;
                else begin length<=pos-12; queued<=1; rd<=0; end
            end
            if(check==1) begin
                layer_ok<=!wrong;
                for_audio<=sum_ok;
                check<=2;
            end else if(check==2) begin
                check<=0;
                if(layer_ok && for_audio) begin
                    tag<=sample;
                    audio<=check_allowed && permit_audio;
                end else malformed<=1;
            end
        end
    end
endmodule
