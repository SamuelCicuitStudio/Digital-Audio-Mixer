// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Mode 0, MSB first, SCK <= CORE_CLK/16. One transaction per select.
// Opcode 0x51 read or 0xa2 write, addr16, data32, CRC8 (poly 07, init 0).
// The next transaction shifts out the result of the previous transaction.
module live_spi(
    input wire clk,rst,cs_n,sck,mosi,
    output wire miso,
    output reg wr,
    output reg [15:0] addr,
    output reg [31:0] data,
    input wire [31:0] status,
    output reg error
);
    (* ASYNC_REG="TRUE" *) reg [2:0] first,sample;
    reg last_cs,last_sck;
    reg [6:0] count;
    reg [7:0] crc,reply_crc;
    reg [63:0] rx,tx;
    // The registered PD command and downstream read mux settle before
    // response capture. The minimum select-high interval stays 16 clocks.
    reg [4:0] wait_read;
    reg [55:0] response;
    wire rise=sample[1] && !last_sck;
    wire fall=!sample[1] && last_sck;
    wire valid=count==64 && crc==0 && (rx[63:56]==8'h51 || rx[63:56]==8'ha2);
    function [7:0] update;
        input [7:0] state;
        input bit_in;
        begin update={state[6:0],1'b0} ^ ((state[7]^bit_in) ? 8'h07 : 8'h00); end
    endfunction
    assign miso=!cs_n && !rst && tx[63];
    always @(posedge clk) begin
        first<={cs_n,sck,mosi}; sample<=first;
        last_cs<=sample[2]; last_sck<=sample[1];
        wr<=0;
        if(rst) begin
            count<=0; last_cs<=1; last_sck<=0; crc<=0; reply_crc<=0;
            response<=0; error<=0; tx<=0; wait_read<=0; addr<=0; data<=0;
        end else begin
            wait_read<={wait_read[3:0],1'b0};
            if(wait_read[4]) response<={8'hc1,addr,status};
            if(sample[2]) begin
                if(!last_cs) begin
                    error<=!valid;
                    if(valid) begin
                        wr<=rx[63:56]==8'ha2;
                        addr<=rx[55:40]; data<=rx[39:8]; wait_read<=1;
                    end else response<={8'he1,16'd0,32'd0};
                end
                count<=0; crc<=0; reply_crc<=0;
            end else if(last_cs) tx<={response,8'd0};
            else if(rise) begin
                rx<={rx[62:0],sample[0]};
                if(count<65) count<=count+1'b1;
                crc<=update(crc,sample[0]);
                if(count<56) reply_crc<=update(reply_crc,tx[63]);
            end else if(fall) begin
                if(count==56) tx<={reply_crc,56'd0};
                else tx<={tx[62:0],1'b0};
            end
        end
    end
endmodule
