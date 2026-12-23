// SPDX-License-Identifier: CERN-OHL-P-2.0
// NET management can be released by SPI. Keep network data and the rear
// PHYs inactive until the clock and session adapters are qualified.
`timescale 1ns/1ps
module betty_c1_live(
`ifdef BETTY_FX3
    input wire FX_PCLK, FX_ONLINE, FX_READ, FX_STROBE,
    inout wire [15:0] FX_DQ,
    output wire FX_READY,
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
    wire net_mdo,net_drive;
    wire [31:0] net_status;
    assign {RAM_CK, RAM_RESET_N, RAM_CS_N} = 3'b001;
    // Keep the intended bidirectional pad cell in the Vivado package test.
    // Only the front PHY management port can turn around.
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
    IOBUF pad11 (.IO(NET_MDIO), .I(net_mdo), .T(!net_drive), .O(readback[11]));
`else
    assign NET_MDIO=net_drive ? net_mdo : 1'bz;
    assign readback = {NET_MDIO, LB_MDIO, LA_MDIO, RAM_RWDS, RAM_DQ7,
                       RAM_DQ6, RAM_DQ5, RAM_DQ4, RAM_DQ3, RAM_DQ2, RAM_DQ1, RAM_DQ0};
`endif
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
    reg stream,host_stream,go,locked,tick,rate96,ever_started;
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
    // A 92-load data replica took 8.24 ns of routing alone to the live
    // coefficient banks. Split those loads without delaying any write.
    (* MAX_FANOUT=32 *) reg [31:0] engine_data;
`endif
    wire audio_ready,usb_enabled;
    wire mute=!(&flags[9:1]) || !locked || !go;
    wire proper=rate96 ? gap>=1297 && gap<=1305 : gap>=2599 && gap<=2607;
    // Raw diagnostic levels, asynchronous to core. Never used as decoded
    // symbols, link indications or mixer permissions. Retain every C1 input.
    // J19 is an MRCC in bank 15 with all five front PHY inputs.
    // Buffer each physical input once. Both the diagnostic sampler and
    // the receiver's IDELAY inputs consume the buffered levels.
    wire [4:0] front_rx_pins = {NET_RX_CTRL,NET_RX_D3,NET_RX_D2,NET_RX_D1,NET_RX_D0};
    wire [4:0] front_rx_levels;
    wire front_rx_clk,front_capture_clk;
    wire idelay_ref_buf,idelay_ready;
`ifdef SYNTHESIS
    wire front_rx_pad;
    wire idelay_feedback,idelay_feedback_buf,idelay_ref,idelay_locked;
    MMCME2_BASE #(
        .BANDWIDTH("OPTIMIZED"),.CLKIN1_PERIOD(8.000),
        .DIVCLK_DIVIDE(1),.CLKFBOUT_MULT_F(8.000),
        .CLKOUT0_DIVIDE_F(5.000),.STARTUP_WAIT("FALSE")
    ) input_delay_clock (
        .CLKIN1(CORE_CLK),.CLKFBIN(idelay_feedback_buf),.RST(RESET),
        .PWRDWN(1'b0),.CLKFBOUT(idelay_feedback),.CLKOUT0(idelay_ref),
        .LOCKED(idelay_locked)
    );
    BUFG input_delay_feedback_buf (.I(idelay_feedback),.O(idelay_feedback_buf));
    BUFG input_delay_reference_buf (.I(idelay_ref),.O(idelay_ref_buf));
    (* IODELAY_GROUP="C1_NET_RX" *)
    IDELAYCTRL #(.SIM_DEVICE("7SERIES")) receive_delay_control (
        .REFCLK(idelay_ref_buf),.RST(!idelay_locked),.RDY(idelay_ready));
    IBUF front_rx_input (.I(NET_RX_CLK), .O(front_rx_pad));
    genvar lane;
    generate for (lane=0; lane<5; lane=lane+1) begin: front_rx_inputs
        IBUF input_buffer (.I(front_rx_pins[lane]), .O(front_rx_levels[lane]));
    end endgenerate
    // Keep only the five bank 15 IDDRs on the low-latency I/O clock.
    BUFIO front_rx_io (.I(front_rx_pad), .O(front_capture_clk));
    BUFR #(.BUFR_DIVIDE("BYPASS"), .SIM_DEVICE("7SERIES")) front_rx_region (
        .I(front_rx_pad), .CE(1'b1), .CLR(1'b0), .O(front_rx_clk));
`else
    assign idelay_ready = 1'b1;
    assign front_rx_levels = front_rx_pins;
    assign front_capture_clk = NET_RX_CLK;
    assign front_rx_clk = NET_RX_CLK;
`endif
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [22:0] pads0,pads;
    // The accessory stream consumes only the first two slots on PLAY0.
    // Sample the spare lane at the normal SAI edge for continuity testing.
    reg spare_sai;
    always @(negedge USB_BCLK) spare_sai<=USB_PLAY1;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [11:0] sense0,sense;
    always @(posedge CORE_CLK) begin
        sense0<=readback; sense<=sense0;
        pads0<={spare_sai,SYNC_IN,
            NET_INT_N,front_rx_clk,front_rx_levels,
            LA_INT_N,LA_RX_CLK,LA_RX_CTRL,LA_RX_D3,LA_RX_D2,LA_RX_D1,LA_RX_D0,
            LB_INT_N,LB_RX_CLK,LB_RX_CTRL,LB_RX_D3,LB_RX_D2,LB_RX_D1,LB_RX_D0};
        pads<=pads0;
    end
    wire [31:0] local_status={23'd0,host_stream,rate96,flags[0],usb_enabled,audio_ready,mute,locked,stream,go};
    wire net_up,net_rx,net_tx,net_writable,net_pending,net_last;
    wire [7:0] net_in,net_out,net_head;
    phy_mdio front_phy(CORE_CLK,rst,flags[6] && flags[5],
        wr && addr==16'h0f05,wr && addr==16'h0f04,data,sense[11],
        net_mdo,net_drive,NET_MDC,NET_RESET_N,net_status,net_up);
    // STM renews only after the DAW has established the peer and epoch.
    // PHY polling alone must never start a capture stream.
    reg [24:0] session_left;
    // Drain four RX banks plus one in-flight wire frame on a fresh grant.
    // Keep the management path running throughout this 100 us guard.
    reg [13:0] drain;
    wire session=session_left!=0 && drain==0;
    always @(posedge CORE_CLK) begin
        if(rst || session_left==0) drain<=14'd12500;
        else if(drain!=0) drain<=drain-1'b1;
        if(rst || !net_up || mute) session_left<=0;
        else if(wr && addr==16'h0f06)
            session_left<=data==32'h50434d01 ? 25'd25000000 : 0;
        else if(session) session_left<=session_left-1'b1;
    end
    rgmii_rx front_rx(front_rx_clk,front_capture_clk,CORE_CLK,hard_reset || !net_up,
        idelay_ready,
        front_rx_levels[3:0],front_rx_levels[4],net_rx,net_in,);
    rgmii_tx front_tx(CORE_CLK,hard_reset || !net_up,net_tx,net_out,
        NET_GTX_CLK,NET_TX_CTRL,{NET_TX_D3,NET_TX_D2,NET_TX_D1,NET_TX_D0});
    wire [31:0] mailbox={net_up,session,net_up && net_writable,
        net_up && net_pending,net_up && net_pending && net_last,19'd0,
        net_up && net_pending ? net_head : 8'd0};
    live_spi sup(CORE_CLK,rst,SUP_CS_N,SUP_SCK,SUP_MOSI,SUP_MISO,wr,addr,data,
                 addr==16'h0f06 || addr==16'h0f07 ? mailbox :
                 addr==16'h0f04 || addr==16'h0f05 ? net_status :
`ifdef BETTY_PD_LIMITS
                 addr==16'h0f03 ? limited_status :
`endif
                 addr==16'h0f00 ? local_status : addr==16'h0f01 ? {9'd0,pads} :
                 addr==16'h0f02 ? {20'd0,sense} : status,error);
    always @(posedge CORE_CLK) begin
        flags0<={~HW_MUTE,AUDIO_PERMIT,CLOCK_LOCK,POWER_GOOD,BROWNOUT_N,
                 AFE_FAULT_N,THERM_TRIP_N,WATCHDOG_OK,CTRL_READY,HOST_ALIVE};
        flags<=flags0;
        sync0<=marker; sync1<=sync0; seen<=sync1;
        tick<=0;
        if(rst) begin
            stream<=0; host_stream<=0; go<=0; gap<=4095; locked<=0; beat<=0; rate96<=1;
        end else begin
            beat<=beat+1'b1;
            if(gap!=4095) gap<=gap+1'b1;
            if(gap>=2610) locked<=0;
            if(sync1!=seen) begin
                gap<=0; locked<=proper;
                tick<=proper && go && locked;
            end
            if(wr && addr==16'h0f00) begin
                go<=data[0] && data[31:3]==0;
                stream<=data[1] && data[0] && data[31:3]==0;
                host_stream<=data[2] && data[0] && data[31:3]==0;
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
    wire accept=wr && addr[15:8]!=8'h0f && (addr!=0 || profile_ok);
`ifdef BETTY_PD_LIMITS
    betty_pd_guard pd_guard(CORE_CLK,rst,accept,addr,data,guarded_addr,guarded_data,guard_state);
    always @(posedge CORE_CLK) begin
        engine_write<=!rst && accept;
        engine_addr<=accept ? guarded_addr : addr;
        engine_data<=guarded_data;
        limited_status<=rst ? 0 : guard_state;
    end
`endif
    betty_system engine(.clk(CORE_CLK),.rst(rst),.hard_reset(hard_reset),.tick(tick),.mute(mute),
`ifdef BETTY_FX3
        .fx_clk(FX_PCLK),.fx_online(FX_ONLINE),.fx_read(FX_READ),.host_stream(host_stream),
        .fx_strobe(FX_STROBE),.fx_dq(FX_DQ),.fx_ready(FX_READY),
`endif
        .heartbeat(flags[0]),.attached(stream && !mute),
`ifdef BETTY_PD_LIMITS
        .wr(engine_write),.addr(engine_addr),.data(engine_data),.status(status),
`else
        .wr(accept),.addr(addr),.data(data),.status(status),
`endif
        .adc_clk(ADC_BCLK),.adc_fs(ADC_FS),.usb_clk(USB_BCLK),.usb_fs(USB_FS),
        .adc_in({ADC_SD1,ADC_SD0}),.usb_in({USB_PLAY1,USB_PLAY0}),
        .dac_out({DAC_SD1,DAC_SD0}),.usb_out({USB_REC1,USB_REC0}),
        .link_in(22'd0),.rx_valid(net_rx),.rx_data(net_in),.network_up(net_up),
        .tx_valid(net_tx),.tx_data(net_out),.host_session(session),
        .write(net_up && wr && addr==16'h0f07 && data[31:9]==0),
        .last(data[8]),.mgmt_byte(data[7:0]),.writable(net_writable),
        .consume(net_up && wr && addr==16'h0f07 && data==32'h80000000),
        .management(net_pending),.mgmt_last(net_last),.mgmt_head(net_head),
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
