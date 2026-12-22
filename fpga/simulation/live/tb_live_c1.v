// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module tb_live_c1;
    reg clk=0,rst=1,sck=0,cs=1,mosi=0,fs=0,bclk=0,mute=1;
    reg spare_sai=0;
    wire miso;
    integer i,n,write_count=0,ticks=0;
    reg [63:0] answer;
    integer bit_clock=0;
    reg stop=0,stop_core=0;
    wire one=1'b1,zero=1'b0;
    tri1 mdio;
    reg respond=0;
    wire [15:0] physts=16'hac00;
    wire [5:0] position=dut.front_phy.pos;
    assign mdio=respond && dut.front_phy.busy && position>=47 ?
        (position==47 ? 1'b0 : physts[63-position]) : 1'bz;
    wire #2 loop_clk=respond && dut.NET_GTX_CLK;
    wire [3:0] loop_d=respond ? {dut.NET_TX_D3,dut.NET_TX_D2,dut.NET_TX_D1,dut.NET_TX_D0} : 4'd1;
    always #4 if(!stop_core) clk=~clk;
    // Converter at nominal 96k. FS is a single bit-clock pulse.
    real half_period=20.345;
    always #(half_period) if(!stop) bclk=~bclk;
    always @(negedge bclk) begin
        fs=bit_clock==255;
        bit_clock=(bit_clock+1)%256;
    end
`ifdef BETTY_FX3
    reg gpif=0;
    always #10 gpif=~gpif;
`endif
    betty_c1_live dut(
`ifdef BETTY_FX3
        .FX_PCLK(gpif),.FX_ONLINE(1'b1),.FX_STROBE(1'b0),.FX_READ(1'b0),
`endif
        .CORE_CLK(clk),.RESET(rst),.HW_MUTE(mute),
        .AUDIO_PERMIT(1'b1),.CLOCK_LOCK(1'b1),.SYNC_IN(1'b1),.POWER_GOOD(1'b1),
        .BROWNOUT_N(1'b1),.AFE_FAULT_N(1'b1),.THERM_TRIP_N(1'b1),
        .WATCHDOG_OK(1'b1),.CTRL_READY(1'b1),.HOST_ALIVE(1'b1),
        .SUP_CS_N(cs),.SUP_SCK(sck),.SUP_MOSI(mosi),.SUP_MISO(miso),
        .ADC_BCLK(bclk),.ADC_FS(fs),.ADC_SD0(1'b0),.ADC_SD1(1'b0),
        .NET_INT_N(1'b1),.NET_RX_CLK(loop_clk),.NET_RX_CTRL(respond && dut.NET_TX_CTRL),
        .NET_RX_D0(loop_d[0]),.NET_RX_D1(loop_d[1]),.NET_RX_D2(loop_d[2]),.NET_RX_D3(loop_d[3]),
        .LA_INT_N(1'b0),.LA_RX_CLK(1'b0),.LA_RX_CTRL(1'b0),.LA_RX_D0(1'b0),
        .LA_RX_D1(1'b1),.LA_RX_D2(1'b0),.LA_RX_D3(1'b0),
        .LB_INT_N(1'b0),.LB_RX_CLK(1'b0),.LB_RX_CTRL(1'b0),.LB_RX_D0(1'b0),
        .LB_RX_D1(1'b0),.LB_RX_D2(1'b1),.LB_RX_D3(1'b0),
        .NET_MDIO(mdio),.LB_MDIO(zero),.LA_MDIO(one),.RAM_RWDS(zero),
        .RAM_DQ7(one),.RAM_DQ6(zero),.RAM_DQ5(zero),.RAM_DQ4(one),
        .RAM_DQ3(zero),.RAM_DQ2(one),.RAM_DQ1(one),.RAM_DQ0(zero),
        .USB_BCLK(bclk),.USB_FS(fs),.USB_PLAY0(1'b0),.USB_PLAY1(spare_sai));
    // Accelerate only the initial power and reset waits for this SPI test.
    defparam dut.front_phy.POWER_WAIT=250;
    defparam dut.front_phy.RESET_WAIT=25;
    always @(posedge clk) begin
        if(dut.wr) write_count<=write_count+1;
        if(dut.tick) ticks<=ticks+1;
    end
    function [7:0] crc;
        input [55:0] bits;
        integer k;
        begin
            crc=0;
            for(k=55;k>=0;k=k-1)
                crc=(crc<<1)^((bits[k]^crc[7]) ? 8'h07 : 0);
        end
    endfunction
    task transaction;
        input [7:0] op;
        input [15:0] addr;
        input [31:0] data;
        input corrupt;
        input integer bits;
        reg [63:0] tx;
        begin
            tx={op,addr,data,crc({op,addr,data})^corrupt};
            @(negedge clk); cs=0;
            for(i=63;i>=64-bits;i=i-1) begin
                mosi=tx[i]; repeat(9) @(negedge clk); sck=1;
                answer[i]=miso; repeat(9) @(negedge clk); sck=0;
            end
            repeat(9) @(negedge clk); cs=1; repeat(16) @(negedge clk);
        end
    endtask
    task fail;
        input [255:0] why;
        begin
            $display("FAIL live_c1 %0s writes=%0d ticks=%0d packet=%h go=%b mute=%b lock=%b",why,
                      write_count,ticks,answer,dut.go,dut.mute,dut.locked); $finish;
        end
    endtask
    initial begin
        repeat(50) @(negedge clk); rst=0;
        repeat(24) @(negedge clk);
        transaction(8'ha2,16'h0c00,32'hb7d00025,1,64);
        if(write_count || !dut.error) fail("bad crc");
        transaction(8'ha2,16'h0c00,32'hb7d00025,0,56);
        if(write_count || !dut.error) fail("truncated");
`ifdef BETTY_PD_LIMITS
        transaction(8'ha2,16'h0c00,32'hb900a005,0,64);
        if(dut.engine.power_status!==32'hb7d00025) fail("limited audio");
        transaction(8'h51,16'h0f03,0,0,64);
        transaction(8'h51,16'h0f03,0,0,64);
        if(answer[39:8]!==32'hb900a005) fail("limited mask readback");
        transaction(8'ha2,16'h0b10,32'h00000010,0,64);
        if(dut.engine.power_status!==0 || dut.limited_status!==0) fail("unauthorized AUX");
        transaction(8'ha2,16'h0c00,32'hb801a005,0,64);
        if(dut.engine.power_status!==0) fail("fifth powered position");
        $display("PASS PD limited SPI admission and revocation");
`endif
        transaction(8'ha2,16'h0c00,32'hb7d00025,0,64);
        if(dut.engine.power_status!==32'hb7d00025 || dut.error) fail("standalone PD");
        transaction(8'h51,16'h0c00,0,0,64);
        transaction(8'ha2,0,32'h000400ff,0,64);
        if(answer[63:8]!==56'hc10c00b7d00025 || crc(answer[63:8])!==answer[7:0])
            fail("read pipeline");
        spare_sai=1;
        repeat(3) @(negedge bclk);
        transaction(8'h51,16'h0f01,0,0,64);
        spare_sai=0;
        transaction(8'h51,16'h0f02,0,0,64);
        if(answer[39:8]!=={9'd0,2'b11,7'h41,7'h02,7'h04}) fail("pad observation");
        transaction(8'ha2,16'h0f00,3,0,64);
        if(answer[39:8]!==32'h00000a96) fail("released pads");
        if(!dut.go || !dut.mute || dut.engine.inputs!==255 || !dut.locked) fail("startup");
        mute=0; repeat(3200) @(negedge clk);
        if(ticks<2 || dut.mute || !dut.usb_enabled) fail("start");
        // Probe the register decoder through the serial interface. A
        // 32-bit good read must survive the packet response pipeline.
        transaction(8'ha2,16'h0e00,32'd11,0,64);
        transaction(8'h51,16'h0e00,0,0,64);
        transaction(8'ha2,16'h2680,32'h20000000,0,64);
        if(answer[63:8]!==56'hc10e00b0000000 || crc(answer[63:8])!==answer[7:0])
            fail("analysis read");
        transaction(8'h51,16'h2680,0,0,64);
        transaction(8'ha2,16'h0d00,32'h04000030,0,64);
        if(answer[63:40]!==24'hc12680 || answer[23:18]!==6'd1 ||
           crc(answer[63:8])!==answer[7:0]) fail("bank progress");
        transaction(8'ha2,0,32'h00140001,0,64);
        if(dut.engine.join_asked || dut.engine.inputs!==255) fail("rack admission");
        transaction(8'ha2,16'h0c00,32'hb7d00035,0,64);
        if(dut.engine.running || dut.engine.live_ready || dut.usb_enabled) fail("bad grant");
        stop=1; repeat(3000) @(negedge clk);
        if(dut.locked || !dut.mute) fail("clock gap");
        // Reacquire after a valid grant. Both clocks must then be
        // stopped with the serial bridges running before asserting RESET.
        stop=0;
`ifdef BETTY_FX3
        transaction(8'ha2,16'h0c00,32'hb7d0012b,0,64);
        transaction(8'ha2,16'h0f00,7,0,64);
`else
        transaction(8'ha2,16'h0c00,32'hb7d00025,0,64);
`endif
        repeat(4400) @(negedge clk);
        if(dut.engine.converters.breset!==0 || dut.engine.controller.breset!==0)
            fail("bridges did not restart");
        stop_core=1; stop=1; #54; rst=1; #2;
        if(dut.hard_reset!==1 || dut.engine.converters.breset!==1 ||
           dut.engine.controller.breset!==1 ||
           {dut.USB_REC1,dut.USB_REC0,dut.DAC_SD1,dut.DAC_SD0}!==4'd0)
            fail("reset during clock loss");
        // A fresh reset permits the other physical rate. An over-speed
        // clock must remove lock without requiring a supervisor command.
        half_period=40.690; stop_core=0; stop=0;
        repeat(100) @(negedge clk); rst=0;
        repeat(12) @(negedge clk);
        transaction(8'ha2,16'h0c00,32'hb7d00025,0,64);
        transaction(8'ha2,0,32'h000000ff,0,64);
        transaction(8'ha2,16'h0f00,3,0,64);
        n=ticks; repeat(10500) @(negedge clk);
        if(dut.locked!==1 || dut.mute!==0 || ticks<n+2 || dut.rate96!==0) fail("48k");
        transaction(8'ha2,0,32'h000400ff,0,64);
        if(dut.rate96!==0 || dut.engine.rate!==0) fail("running rate change");
        half_period=20.345; repeat(3650) @(negedge clk);
        if(dut.locked!==0 || dut.mute!==1) fail("wrong frame rate");
        if(dut.NET_RESET_N!==0) fail("unexpected PHY enable");
        transaction(8'ha2,16'h0f05,32'h4e455401,0,64);
        transaction(8'h51,16'h0f04,0,0,64);
        transaction(8'h51,16'h0f04,0,0,64);
        if(answer[39:8]!==32'h40030000) fail("PHY reset release");
        // No PHY responds to the read. The pulled-up bus must report a
        // failed turnaround, never a valid FFFF status word.
        transaction(8'ha2,16'h0f04,32'h08110000,0,64);
        repeat(3300) @(negedge clk);
        transaction(8'h51,16'h0f04,0,0,64);
        transaction(8'h51,16'h0f04,0,0,64);
        if(answer[39:8]!==32'h7103ffff) fail("MDIO turnaround");
        respond=1;
        transaction(8'ha2,16'h0f04,32'h10110000,0,64);
        repeat(3300) @(negedge clk);
        if(!dut.net_up || dut.session) fail("PHY link admission");
        mute=1;
        transaction(8'ha2,16'h0f06,32'h50434d01,0,64);
        if(dut.session) fail("muted capture");
        for(n=0;n<60;n=n+1)
            transaction(8'ha2,16'h0f07,n+1+(n==59 ? 256 : 0),0,64);
        repeat(300) @(negedge clk);
        transaction(8'h51,16'h0f07,0,0,64);
        transaction(8'h51,16'h0f07,0,0,64);
        if(answer[39:8]!==32'hb0000001) fail("muted recovery read");
        transaction(8'ha2,16'h0f07,32'h80000000,0,64);
        if(dut.net_head!==2) fail("management advance");
        half_period=40.690; mute=0;
        repeat(15000) @(negedge clk);
        if(dut.mute || dut.session) fail("automatic capture");
        transaction(8'ha2,16'h0f06,32'h50434d01,0,64);
        if(dut.session) fail("stale frame guard");
        repeat(12510) @(negedge clk);
        if(!dut.session) fail("capture grant");
        mute=1;
        repeat(8) @(negedge clk);
        if(dut.session || !dut.net_up || !dut.net_pending) fail("mute separation");
        transaction(8'ha2,16'h0f05,0,0,64);
        if(dut.net_up || dut.net_pending || dut.NET_TX_CTRL) fail("stale PHY data");
        $display("PASS live muted SPI to RGMII loop and mailbox flush");
        if(dut.NET_RESET_N!==0 || dut.NET_MDC!==0 || mdio!==1)
            fail("MDIO park");
        $display("PASS live SPI PHY release, missing response and disable");
        $display("PASS live_c1 rates=2 overspeed=1 readback=1 reset_stopped=1 pads=35 writes=%0d ticks=%0d crc=1 truncation=1 clock_loss=1 pd=1",write_count,ticks);
        $finish;
    end
endmodule
