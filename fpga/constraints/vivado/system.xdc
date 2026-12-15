# SPDX-License-Identifier: CERN-OHL-P-2.0
# Match the three rising-edge periods in constraints/ise/system.ucf.
# No board pinout, external delays, clock groups or path exceptions assumed.
create_clock -name core_clk      -period  8.000 -waveform {0 4}  [get_ports clk]
create_clock -name converter_clk -period 20.000 -waveform {0 10} [get_ports adc_clk]
create_clock -name peer_clk      -period 20.000 -waveform {0 10} [get_ports usb_clk]
