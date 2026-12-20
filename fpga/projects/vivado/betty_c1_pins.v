// SPDX-License-Identifier: CERN-OHL-P-2.0
// C1 package and direction review only. Never use as a mixer image.
// A single SPI mode 0 byte per select, MSB first. Read results one byte later.
// Keep SCK <= CORE_CLK/16 and CS high for >= 8 core cycles between bytes.
`timescale 1ns/1ps
module betty_c1_pins(
    input wire CORE_CLK, RESET, HW_MUTE, AUDIO_PERMIT, CLOCK_LOCK, SYNC_IN,
    input wire POWER_GOOD, BROWNOUT_N, AFE_FAULT_N, THERM_TRIP_N, WATCHDOG_OK,
    input wire CTRL_READY, HOST_ALIVE, SUP_CS_N, SUP_SCK, SUP_MOSI,
    output wire SUP_MISO, SUP_IRQ_N, CORE_ALIVE,
    output wire DIAG_OWNER, DIAG_FAULT, DIAG_READY, DIAG_DEADLINE,
    input wire ADC_BCLK, ADC_FS, ADC_SD0, ADC_SD1,
    output wire DAC_SD0, DAC_SD1,
    input wire USB_BCLK, USB_FS, USB_PLAY0, USB_PLAY1,
    output wire USB_REC0, USB_REC1,
    inout wire RAM_RWDS, RAM_DQ0, RAM_DQ1, RAM_DQ2, RAM_DQ3,
               RAM_DQ4, RAM_DQ5, RAM_DQ6, RAM_DQ7,
    output wire RAM_CK, RAM_RESET_N, RAM_CS_N,
    input wire NET_INT_N, NET_RX_CLK, NET_RX_CTRL, NET_RX_D0, NET_RX_D1, NET_RX_D2, NET_RX_D3,
    output wire NET_TX_CTRL, NET_GTX_CLK, NET_RESET_N, NET_MDC, NET_TX_D0, NET_TX_D1, NET_TX_D2, NET_TX_D3,
    inout wire NET_MDIO,
    input wire LA_INT_N, LA_RX_CLK, LA_RX_CTRL, LA_RX_D0, LA_RX_D1, LA_RX_D2, LA_RX_D3,
    output wire LA_TX_CTRL, LA_GTX_CLK, LA_RESET_N, LA_MDC, LA_TX_D0, LA_TX_D1, LA_TX_D2, LA_TX_D3,
    inout wire LA_MDIO,
    input wire LB_INT_N, LB_RX_CLK, LB_RX_CTRL, LB_RX_D0, LB_RX_D1, LB_RX_D2, LB_RX_D3,
    output wire LB_TX_CTRL, LB_GTX_CLK, LB_RESET_N, LB_MDC, LB_TX_D0, LB_TX_D1, LB_TX_D2, LB_TX_D3,
    inout wire LB_MDIO
);
    // Hold the peripherals in reset and leave all bidirectional pins released.
    assign {USB_REC1, USB_REC0, DAC_SD1, DAC_SD0} = 4'b0;
    assign {RAM_CK, RAM_RESET_N, RAM_CS_N} = 3'b001;
    // Keep the intended bidirectional pad cell in the Vivado package test.
    // T is hardwired to receive. There is no path from SPI to an output enable.
    wire [11:0] readback;
`ifdef SYNTHESIS
    (* DONT_TOUCH="TRUE" *) IOBUF pad0 (.IO(RAM_DQ0), .I(1'b0), .T(1'b1), .O(readback[0]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad1 (.IO(RAM_DQ1), .I(1'b0), .T(1'b1), .O(readback[1]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad2 (.IO(RAM_DQ2), .I(1'b0), .T(1'b1), .O(readback[2]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad3 (.IO(RAM_DQ3), .I(1'b0), .T(1'b1), .O(readback[3]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad4 (.IO(RAM_DQ4), .I(1'b0), .T(1'b1), .O(readback[4]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad5 (.IO(RAM_DQ5), .I(1'b0), .T(1'b1), .O(readback[5]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad6 (.IO(RAM_DQ6), .I(1'b0), .T(1'b1), .O(readback[6]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad7 (.IO(RAM_DQ7), .I(1'b0), .T(1'b1), .O(readback[7]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad8 (.IO(RAM_RWDS), .I(1'b0), .T(1'b1), .O(readback[8]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad9 (.IO(LA_MDIO), .I(1'b0), .T(1'b1), .O(readback[9]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad10 (.IO(LB_MDIO), .I(1'b0), .T(1'b1), .O(readback[10]));
    (* DONT_TOUCH="TRUE" *) IOBUF pad11 (.IO(NET_MDIO), .I(1'b0), .T(1'b1), .O(readback[11]));
`else
    assign readback = {NET_MDIO, LB_MDIO, LA_MDIO, RAM_RWDS, RAM_DQ7,
                       RAM_DQ6, RAM_DQ5, RAM_DQ4, RAM_DQ3, RAM_DQ2, RAM_DQ1, RAM_DQ0};
`endif
    assign {NET_TX_CTRL, NET_GTX_CLK, NET_RESET_N, NET_MDC,
            NET_TX_D3, NET_TX_D2, NET_TX_D1, NET_TX_D0} = 8'b0;
    assign {LA_TX_CTRL, LA_GTX_CLK, LA_RESET_N, LA_MDC,
            LA_TX_D3, LA_TX_D2, LA_TX_D1, LA_TX_D0} = 8'b0;
    assign {LB_TX_CTRL, LB_GTX_CLK, LB_RESET_N, LB_MDC,
            LB_TX_D3, LB_TX_D2, LB_TX_D1, LB_TX_D0} = 8'b0;
    assign SUP_IRQ_N = 1'b1;
    assign {CORE_ALIVE, DIAG_OWNER, DIAG_FAULT, DIAG_READY, DIAG_DEADLINE} = 5'b00100;

    // These are sampled levels, never decoded audio, RGMII frames or grants.
    wire [63:0] pads = {
        5'b0, SYNC_IN, readback[8], AFE_FAULT_N,
        readback[7:0],
        readback[11], NET_INT_N, NET_RX_CLK, NET_RX_CTRL, NET_RX_D3, NET_RX_D2, NET_RX_D1, NET_RX_D0,
        readback[9], LA_INT_N, LA_RX_CLK, LA_RX_CTRL, LA_RX_D3, LA_RX_D2, LA_RX_D1, LA_RX_D0,
        readback[10], LB_INT_N, LB_RX_CLK, LB_RX_CTRL, LB_RX_D3, LB_RX_D2, LB_RX_D1, LB_RX_D0,
        USB_BCLK, USB_FS, USB_PLAY1, USB_PLAY0, ADC_BCLK, ADC_FS, ADC_SD1, ADC_SD0,
        HOST_ALIVE, CTRL_READY, WATCHDOG_OK, THERM_TRIP_N,
        BROWNOUT_N, POWER_GOOD, CLOCK_LOCK, AUDIO_PERMIT,
        7'b0, HW_MUTE
    };
    (* ASYNC_REG="TRUE" *) reg [63:0] first, sample;
    (* ASYNC_REG="TRUE" *) reg [1:0] cs=3, sck=0, mosi=0, reset_pipe=3;
    reg last_sck=0, last_cs=1;
    reg [3:0] count=0;
    reg [7:0] command=0, reply=0, tx=0;
    assign SUP_MISO = (RESET || SUP_CS_N) ? 1'b0 : tx[7];

    always @(posedge CORE_CLK) begin
        reset_pipe <= {reset_pipe[0], RESET};
        cs <= {cs[0], SUP_CS_N};
        sck <= {sck[0], SUP_SCK};
        mosi <= {mosi[0], SUP_MOSI};
        first <= pads;
        sample <= first;
        last_sck <= sck[1];
        last_cs <= cs[1];
        if (reset_pipe[1]) begin
            count <= 0;
            reply <= 0;
            tx <= 0;
        end else if (cs[1]) begin
            count <= 0;
            if (!last_cs) begin
                // Ignore partial, oversized and unknown frames.
                reply <= 0;
                if (count == 8) begin
                    if (command == 8'ha5) reply <= 8'hc1;
                    else if (command[7:3] == 5'b00010)
                        reply <= sample[command[2:0]*8+:8];
                end
            end
            tx <= reply;
        end else if (sck[1] && !last_sck) begin
            command <= {command[6:0],mosi[1]};
            if (count < 9) count <= count+1'b1;
        end else if (!sck[1] && last_sck) begin
            tx <= {tx[6:0],1'b0};
        end
    end
endmodule
