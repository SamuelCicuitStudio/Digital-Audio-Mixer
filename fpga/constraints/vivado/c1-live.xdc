# SPDX-License-Identifier: MIT
# C1 96 kHz operation at 256 bit clocks per frame. C1 package file supplies core.
create_clock -name converter_clk -period 40.690 [get_ports ADC_BCLK]
create_clock -name peer_clk -period 40.690 [get_ports USB_BCLK]
# Live C1 interface budget. See docs/LIVE-C1.md for timing assumptions.
# ADC 1.8 V secondary half-cycle (15 ns) and DAC setup/hold (10/5 ns).
# Add a candidate 1 ns skew/board allowance either way.
set_input_delay -clock converter_clk -clock_fall -min -1.0 [get_ports {ADC_SD0 ADC_SD1}]
set_input_delay -clock converter_clk -clock_fall -max 16.0 [get_ports {ADC_SD0 ADC_SD1}]
set_output_delay -clock converter_clk -min -6.0 [get_ports {DAC_SD0 DAC_SD1}]
set_output_delay -clock converter_clk -max 11.0 [get_ports {DAC_SD0 DAC_SD1}]
# The external one-bit markers require a verified phase at U43.
set_input_delay -clock converter_clk -clock_fall -min -1.0 [get_ports ADC_FS]
set_input_delay -clock converter_clk -clock_fall -max 12.0 [get_ports ADC_FS]
set_input_delay -clock peer_clk -clock_fall -min -1.0 [get_ports USB_FS]
set_input_delay -clock peer_clk -clock_fall -max 12.0 [get_ports USB_FS]
# U15 B->A clock, U2 slave TX and U10 A->B data plus/minus 1 ns.
# Falling launch to the NEXT falling sample. No multicycle exception.
set_input_delay -clock peer_clk -clock_fall -min 7.5 [get_ports {USB_PLAY0 USB_PLAY1}]
set_input_delay -clock peer_clk -clock_fall -max 28.0 [get_ports {USB_PLAY0 USB_PLAY1}]
# U2 1.5/1.0 ns, U10 and U15 B->A 0.5..7 ns, plus/minus 1 ns.
set_output_delay -clock peer_clk -min -8.5 [get_ports {USB_REC0 USB_REC1}]
set_output_delay -clock peer_clk -max 9.0 [get_ports {USB_REC0 USB_REC1}]
set_property IOB TRUE [get_ports {DAC_SD0 DAC_SD1 USB_REC0 USB_REC1}]
# Synchronizer inputs and SPI are asynchronous. Bound pad routing without
# claiming an edge relationship to the STM32 or the safety controller.
# MDC changes every 25 core cycles. Bound data, output enable and reset.
set_max_delay -datapath_only 12.000 -from [get_clocks core] -to [get_ports {NET_MDC NET_MDIO NET_RESET_N}]
set_max_delay -datapath_only 7.000 -from [get_ports {RESET HW_MUTE AUDIO_PERMIT CLOCK_LOCK POWER_GOOD BROWNOUT_N AFE_FAULT_N THERM_TRIP_N WATCHDOG_OK CTRL_READY HOST_ALIVE SUP_CS_N SUP_SCK SUP_MOSI}]
set_max_delay -datapath_only 7.000 -from [get_ports {RAM_DQ* RAM_RWDS NET_MDIO LA_MDIO LB_MDIO}]
set_max_delay -datapath_only 7.000 -from [get_ports {SYNC_IN NET_INT_N LA_RX_* LA_INT_N LB_RX_* LB_INT_N}]
# Front NETWORK only. Provisional 2 ns centre, +/-0.75 ns aggregate
# uncertainty in the incoming data boundary relative to each RXC edge.
create_clock -name net_rx -period 8.000 [get_ports NET_RX_CLK]
set_input_delay -clock net_rx -min 1.250 [get_ports {NET_RX_D* NET_RX_CTRL}]
set_input_delay -clock net_rx -max 2.750 [get_ports {NET_RX_D* NET_RX_CTRL}]
set_input_delay -clock net_rx -clock_fall -add_delay -min 1.250 [get_ports {NET_RX_D* NET_RX_CTRL}]
set_input_delay -clock net_rx -clock_fall -add_delay -max 2.750 [get_ports {NET_RX_D* NET_RX_CTRL}]
# Forwarded GTX is edge aligned. Model PHY capture 2 ns later with
# 1 ns reserved on each side for aperture, skew and delay variation.
create_generated_clock -name net_tx -source [get_ports CORE_CLK] -edges {1 2 3} -edge_shift {2.000 2.000 2.000} [get_ports NET_GTX_CLK]
set_output_delay -clock net_tx -min -1.000 [get_ports {NET_TX_CTRL NET_TX_D*}]
set_output_delay -clock net_tx -max 1.000 [get_ports {NET_TX_CTRL NET_TX_D*}]
set_output_delay -clock net_tx -clock_fall -add_delay -min -1.000 [get_ports {NET_TX_CTRL NET_TX_D*}]
set_output_delay -clock net_tx -clock_fall -add_delay -max 1.000 [get_ports {NET_TX_CTRL NET_TX_D*}]
set_max_delay -datapath_only 12.000 -from [get_clocks core] -to [get_ports {SUP_MISO SUP_IRQ_N CORE_ALIVE DIAG_FAULT DIAG_READY DIAG_DEADLINE}]
