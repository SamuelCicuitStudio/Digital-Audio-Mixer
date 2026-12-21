// SPDX-License-Identifier: CERN-OHL-P-2.0
// Local C1 implementation study. Park Ethernet ports, external RAM and
// RF-independent control lines until physical adapters are qualified.
`timescale 1ns/1ps
module betty_c1_live(
`ifdef BETTY_PCIE
    input wire PCIE_REF_P,PCIE_REF_N,PCIE_PERST_N,PCIE_RX_P,PCIE_RX_N,
    output wire PCIE_TX_P,PCIE_TX_N,
`endif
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

    wire hard_reset,adc_reset;
    reset_release core_sync(CORE_CLK,RESET,hard_reset);
    // RAM enables and arithmetic reset only from a core-synchronous flop.
    // The serial bridges separately retain immediate asynchronous inhibit.
    (* MAX_FANOUT=256 *) reg rst=1'b1;
    always @(posedge CORE_CLK) rst<=hard_reset;
    reset_release adc_sync(ADC_BCLK,RESET,adc_reset);
    (* ASYNC_REG="TRUE" *) reg [9:0] flags0,flags;
    // Eight bit clocks after each correct 256-bit frame boundary.
    reg [7:0] bcount;
    reg acquired,marker;
    reg [7:0] settle;
    always @(posedge ADC_BCLK) begin
        if(adc_reset) begin
            marker<=0; bcount<=0; acquired<=0; settle<=0;
        end else begin
            settle<={settle[6:0],ADC_FS && acquired && bcount==255};
            if(settle[7]) marker<=~marker;
            if(ADC_FS) begin acquired<=1; bcount<=0; end
            else if(bcount!=255) bcount<=bcount+1'b1;
            else acquired<=0;
        end
    end
    (* ASYNC_REG="TRUE" *) reg sync0,sync1;
    reg seen;
    reg [11:0] gap;
    reg [23:0] beat;
    reg stream,go,locked,tick,rate96,ever_started;
    wire [15:0] addr;
    wire [31:0] data,status;
    wire wr,error;
`ifdef BETTY_PD_LIMITS
    wire [31:0] guard_state,guarded_data;
    wire [15:0] guarded_addr;
    reg [31:0] limited_status;
    // Keep the PD decoder off the high fanout register bus. Carry the
    // strobe, address and value together. Match status to the core lease.
    (* MAX_FANOUT=128 *) reg engine_write;
    (* MAX_FANOUT=128 *) reg [15:0] engine_addr;
    (* MAX_FANOUT=128 *) reg [31:0] engine_data;
`endif
    wire audio_ready,usb_enabled;
`ifdef BETTY_PCIE
    wire [31:0] native_status;
    wire [287:0] native_play,native_capture;
    wire native_allowed,native_active,native_valid;
`endif
    wire mute=!(&flags[9:1]) || !locked || !go;
    wire proper=rate96 ? gap>=1297 && gap<=1305 : gap>=2599 && gap<=2607;
    // Raw diagnostic levels, asynchronous to core. Never used as decoded
    // symbols, link indications or mixer permissions. Retain every C1 input.
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [21:0] pads0,pads;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [11:0] sense0,sense;
    always @(posedge CORE_CLK) begin
        sense0<=readback; sense<=sense0;
        pads0<={SYNC_IN,
            NET_INT_N,NET_RX_CLK,NET_RX_CTRL,NET_RX_D3,NET_RX_D2,NET_RX_D1,NET_RX_D0,
            LA_INT_N,LA_RX_CLK,LA_RX_CTRL,LA_RX_D3,LA_RX_D2,LA_RX_D1,LA_RX_D0,
            LB_INT_N,LB_RX_CLK,LB_RX_CTRL,LB_RX_D3,LB_RX_D2,LB_RX_D1,LB_RX_D0};
        pads<=pads0;
    end
    wire [31:0] local_status={24'd0,rate96,flags[0],usb_enabled,audio_ready,mute,locked,stream,go};
    live_spi sup(CORE_CLK,rst,SUP_CS_N,SUP_SCK,SUP_MOSI,SUP_MISO,wr,addr,data,
`ifdef BETTY_PD_LIMITS
                 addr==16'h0f03 ? limited_status :
`endif
`ifdef BETTY_PCIE
                 addr==16'h0f04 ? native_status :
`endif
                 addr==16'h0f00 ? local_status : addr==16'h0f01 ? {10'd0,pads} :
                 addr==16'h0f02 ? {20'd0,sense} : status,error);
    always @(posedge CORE_CLK) begin
        flags0<={~HW_MUTE,AUDIO_PERMIT,CLOCK_LOCK,POWER_GOOD,BROWNOUT_N,
                 AFE_FAULT_N,THERM_TRIP_N,WATCHDOG_OK,CTRL_READY,HOST_ALIVE};
        flags<=flags0;
        sync0<=marker; sync1<=sync0; seen<=sync1;
        tick<=0;
        if(rst) begin
            stream<=0; go<=0; gap<=4095; locked<=0; beat<=0; rate96<=1;
        end else begin
            beat<=beat+1'b1;
            if(gap!=4095) gap<=gap+1'b1;
            if(gap>=2610) locked<=0;
            if(sync1!=seen) begin
                gap<=0; locked<=proper;
                tick<=proper && go && locked;
            end
            if(wr && addr==16'h0f00) begin
                go<=data[0] && data[31:2]==0; stream<=data[1] && data[31:2]==0;
            end
            if(wr && addr==0 && !go && !ever_started && data[31:19]==0 && data[17:12]==0)
                rate96<=data[18];
        end
    end
    // Live C1 accepts 48/96 kHz standalone profiles. Keep the cold rate
    // stable through pause/resume. A new physical rate requires reset.
    always @(posedge CORE_CLK) begin
        if(rst) ever_started<=0;
        else if(go) ever_started<=1;
    end
    wire profile_ok=data[31:19]==0 && data[17:12]==0 &&
                    ((!ever_started && !go) || data[18]==rate96);
    wire accept=wr && addr!=16'h0f00 && (addr!=0 || profile_ok);
`ifdef BETTY_PD_LIMITS
    betty_pd_guard pd_guard(CORE_CLK,rst,accept,addr,data,guarded_addr,guarded_data,guard_state);
    always @(posedge CORE_CLK) begin
        engine_write<=!rst && accept;
        engine_addr<=accept ? guarded_addr : addr;
        engine_data<=guarded_data;
        limited_status<=rst ? 0 : guard_state;
    end
`endif
`ifdef BETTY_PCIE
    betty_pcie_port native(.ref_p(PCIE_REF_P),.ref_n(PCIE_REF_N),.perst_n(PCIE_PERST_N),
        .rx_p(PCIE_RX_P),.rx_n(PCIE_RX_N),.tx_p(PCIE_TX_P),.tx_n(PCIE_TX_N),
        .clk(CORE_CLK),.rst(rst),.tick(tick),.rate96(rate96),
        .allowed(native_allowed && !stream && !mute && flags[0] && limited_status==0),
        .command(accept && addr==16'h0f04),.control(data),.capture(native_capture),
        .playback(native_play),.valid(native_valid),.active(native_active),.status(native_status));
`endif
    betty_system engine(.clk(CORE_CLK),.rst(rst),.hard_reset(hard_reset),.tick(tick),.mute(mute),
        .heartbeat(flags[0]),.attached(stream && !mute),
`ifdef BETTY_PCIE
        .native_capture(native_capture),.native_allowed(native_allowed),
        .native_play(native_play),.native_valid(native_valid),.native_active(native_active),
`endif
`ifdef BETTY_PD_LIMITS
        .wr(engine_write),.addr(engine_addr),.data(engine_data),.status(status),
`else
        .wr(accept),.addr(addr),.data(data),.status(status),
`endif
        .adc_clk(ADC_BCLK),.adc_fs(ADC_FS),.usb_clk(USB_BCLK),.usb_fs(USB_FS),
        .adc_in({ADC_SD1,ADC_SD0}),.usb_in({USB_PLAY1,USB_PLAY0}),
        .dac_out({DAC_SD1,DAC_SD0}),.usb_out({USB_REC1,USB_REC0}),
        .link_in(22'd0),.rx_valid(1'b0),.rx_data(8'd0),.network_up(1'b0),
        .host_session(1'b0),.write(1'b0),.last(1'b0),.mgmt_byte(8'd0),.consume(1'b0),
        .audio_ready(audio_ready),.usb_enabled(usb_enabled));
    reg deadline;
    always @(posedge CORE_CLK) begin
        if(rst || mute) deadline<=0;
        else if(tick) deadline<=!audio_ready;
    end
    assign CORE_ALIVE=beat[19];
    assign DIAG_READY=audio_ready && !mute;
    assign DIAG_FAULT=mute || error;
    assign DIAG_OWNER=1'b0;
    assign DIAG_DEADLINE=deadline;
    assign SUP_IRQ_N=!(error || deadline || (go && mute));
endmodule
