// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// CRC-32/ISO-HDLC. Initialize with all ones and complement after the last byte.
module crc32_byte(input wire [31:0] state, input wire [7:0] value, output reg [31:0] next);
    integer i;
    always @* begin
        next=state;
        for(i=0;i<8;i=i+1)
            next=(next>>1)^((next[0]^value[i]) ? 32'hedb88320 : 32'b0);
    end
endmodule
