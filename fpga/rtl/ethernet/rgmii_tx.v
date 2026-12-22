// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
// Gigabit full duplex. Clock and data are edge aligned at the transmitter.
// Enable the PHY's TX clock delay before permitting traffic.
module rgmii_tx(
    input wire clk, clear, valid,
    input wire [7:0] data,
    output wire tx_clk,tx_ctl,
    output wire [3:0] txd
);
    wire [5:0] first={1'b1,valid,valid ? data[3:0] : 4'd0};
    wire [5:0] second={1'b0,valid,valid ? data[7:4] : 4'd0};
`ifdef SYNTHESIS
    wire [5:0] pads;
    genvar i;
    generate for(i=0;i<6;i=i+1) begin: output_ddr
        ODDR #(.DDR_CLK_EDGE("SAME_EDGE"),.SRTYPE("ASYNC")) launch(
            .C(clk),.CE(1'b1),.R(clear),.S(1'b0),.D1(first[i]),.D2(second[i]),.Q(pads[i]));
    end endgenerate
`else
    reg [5:0] pads,held;
    always @(posedge clk or negedge clk or posedge clear)
        if(clear) begin pads<=0; held<=0; end
        else if(clk) begin pads<=first; held<=second; end
        else pads<=held;
`endif
    assign {tx_clk,tx_ctl,txd}=pads;
endmodule
