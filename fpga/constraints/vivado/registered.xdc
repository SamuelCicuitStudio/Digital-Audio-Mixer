# SPDX-License-Identifier: MIT
# Candidate peer timing budgets in ns at the FPGA package, including board skew.
# Same peer timing windows as interfaces.xdc. The core peer must use a
# reference delayed 3 ns relative to the incoming core clock. Sample the
# previous output at +3 ns and the new output at +11 ns. Enforce both edges.
set_property IOB TRUE [get_ports -filter {DIRECTION == OUT}]
# Match the half-cycle TDM window. Check edge rates and ringing on the PCB.
set_property SLEW FAST [get_ports {dac_out[*] usb_out[*]}]
set_input_delay -clock [get_clocks converter_clk] -clock_fall -min 0.5 [get_ports {adc_fs adc_in[*]}]
set_input_delay -clock [get_clocks converter_clk] -clock_fall -max 2 [get_ports {adc_fs adc_in[*]}]
set_output_delay -clock [get_clocks converter_clk] -min -0.25 [get_ports {dac_out[*]}]
set_output_delay -clock [get_clocks converter_clk] -max 2 [get_ports {dac_out[*]}]
set_input_delay -clock [get_clocks peer_clk] -clock_fall -min 0.5 [get_ports {usb_fs usb_in[*]}]
set_input_delay -clock [get_clocks peer_clk] -clock_fall -max 2 [get_ports {usb_fs usb_in[*]}]
set_output_delay -clock [get_clocks peer_clk] -min -0.25 [get_ports {usb_out[*]}]
set_output_delay -clock [get_clocks peer_clk] -max 2 [get_ports {usb_out[*]}]
set_input_delay -clock [get_clocks core_clk] -min 3.5 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_input_delay -clock [get_clocks core_clk] -max 4 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_output_delay -clock [get_clocks core_clk] -min -3.25 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
set_output_delay -clock [get_clocks core_clk] -max -2 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
