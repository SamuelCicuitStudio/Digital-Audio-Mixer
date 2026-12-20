// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
module tb_c1_pins;
    reg clk=0, reset=1, cs=1, sck=0, mosi=0, mute=1;
    wire miso, irq, alive, ready, fault, deadline, owner;
    wire [3:0] audio;
    wire [2:0] memory;
    wire [11:0] released;
    wire [23:0] phys;
    always #4 clk = ~clk;
    betty_c1_pins dut(
        .CORE_CLK(clk), .RESET(reset), .SUP_CS_N(cs), .SUP_SCK(sck),
        .SUP_MOSI(mosi), .SUP_MISO(miso), .SUP_IRQ_N(irq), .HW_MUTE(mute),
        .CORE_ALIVE(alive), .DIAG_READY(ready), .DIAG_FAULT(fault),
        .DIAG_DEADLINE(deadline), .DIAG_OWNER(owner),
        .DAC_SD0(audio[0]), .DAC_SD1(audio[1]), .USB_REC0(audio[2]), .USB_REC1(audio[3]),
        .RAM_RESET_N(memory[0]), .RAM_CK(memory[1]), .RAM_CS_N(memory[2]),
        .RAM_RWDS(released[8]), .RAM_DQ0(released[0]), .RAM_DQ1(released[1]),
        .RAM_DQ2(released[2]), .RAM_DQ3(released[3]), .RAM_DQ4(released[4]),
        .RAM_DQ5(released[5]), .RAM_DQ6(released[6]), .RAM_DQ7(released[7]),
        .LA_MDIO(released[9]), .LA_INT_N(1'b1), .LA_RX_CLK(1'b0), .LA_RX_CTRL(1'b0),
        .LA_RX_D0(1'b0), .LA_RX_D1(1'b1), .LA_RX_D2(1'b0), .LA_RX_D3(1'b1),
        .LA_GTX_CLK(phys[0]), .LA_RESET_N(phys[1]), .LA_TX_CTRL(phys[2]), .LA_MDC(phys[3]),
        .LA_TX_D0(phys[4]), .LA_TX_D1(phys[5]), .LA_TX_D2(phys[6]), .LA_TX_D3(phys[7]),
        .LB_MDIO(released[10]), .LB_INT_N(1'b1), .LB_RX_CLK(1'b0), .LB_RX_CTRL(1'b0),
        .LB_RX_D0(1'b0), .LB_RX_D1(1'b1), .LB_RX_D2(1'b0), .LB_RX_D3(1'b1),
        .LB_GTX_CLK(phys[8]), .LB_RESET_N(phys[9]), .LB_TX_CTRL(phys[10]), .LB_MDC(phys[11]),
        .LB_TX_D0(phys[12]), .LB_TX_D1(phys[13]), .LB_TX_D2(phys[14]), .LB_TX_D3(phys[15]),
        .NET_MDIO(released[11]), .NET_INT_N(1'b1), .NET_RX_CLK(1'b0), .NET_RX_CTRL(1'b0),
        .NET_RX_D0(1'b0), .NET_RX_D1(1'b1), .NET_RX_D2(1'b0), .NET_RX_D3(1'b1),
        .NET_GTX_CLK(phys[16]), .NET_RESET_N(phys[17]), .NET_TX_CTRL(phys[18]), .NET_MDC(phys[19]),
        .NET_TX_D0(phys[20]), .NET_TX_D1(phys[21]), .NET_TX_D2(phys[22]), .NET_TX_D3(phys[23]),
        .SYNC_IN(1'b1), .AFE_FAULT_N(1'b1), .AUDIO_PERMIT(1'b0), .CLOCK_LOCK(1'b1),
        .POWER_GOOD(1'b1), .BROWNOUT_N(1'b1), .THERM_TRIP_N(1'b1),
        .WATCHDOG_OK(1'b1), .CTRL_READY(1'b0), .HOST_ALIVE(1'b0),
        .USB_BCLK(1'b1), .USB_FS(1'b0), .USB_PLAY1(1'b1), .USB_PLAY0(1'b0),
        .ADC_BCLK(1'b1), .ADC_FS(1'b0), .ADC_SD1(1'b1), .ADC_SD0(1'b0)
    );
    always @(posedge clk)
        if (released !== 12'bz || memory !== 3'b100 || phys !== 24'b0 ||
            audio !== 4'b0 || {irq,alive,ready,fault,deadline,owner} !== 6'b100100)
            $fatal(1,"unexpected peripheral control");

    task transfer;
        input [7:0] request;
        input integer bits;
        input [7:0] expected;
        integer bitno;
        reg [7:0] response;
        begin
            cs=0;
            response=0;
            for(bitno=0;bitno<bits;bitno=bitno+1) begin
                mosi=request[7-bitno%8];
                #64 sck=1;
                response={response[6:0],miso};
                #64 sck=0;
            end
            #32 cs=1;
            #64;
            if(bits==8 && response !== expected) $fatal(1,"reply %h expected %h",response,expected);
        end
    endtask
    initial begin
        #81 reset=0;
        #83;
        transfer(8'ha5,8,0);
        transfer(8'h10,8,8'hc1);
        transfer(8'h11,8,1);
        transfer(8'h12,8,8'h3e);
        transfer(8'ha5,8,8'haa);
        transfer(8'ha5,7,0);
        transfer(8'ha5,8,0);
        transfer(8'ha5,9,0);
        transfer(8'hff,8,0);
        transfer(8'ha5,8,0);
        reset=1; #100 reset=0; #100;
        transfer(8'h10,8,0);
        $display("PASS C1 package idle levels, SPI readback, reset and malformed transfers");
        $finish;
    end
endmodule
