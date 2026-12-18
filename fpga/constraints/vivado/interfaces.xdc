# SPDX-License-Identifier: MIT
# Candidate peer timing budgets in ns at the FPGA package, including board skew.
set_input_delay -clock [get_clocks converter_clk] -clock_fall -min 0.5 [get_ports {adc_fs adc_in[*]}]
set_input_delay -clock [get_clocks converter_clk] -clock_fall -max 2 [get_ports {adc_fs adc_in[*]}]
set_output_delay -clock [get_clocks converter_clk] -min -0.25 [get_ports {dac_out[*]}]
set_output_delay -clock [get_clocks converter_clk] -max 2 [get_ports {dac_out[*]}]
set_input_delay -clock [get_clocks peer_clk] -clock_fall -min 0.5 [get_ports {usb_fs usb_in[*]}]
set_input_delay -clock [get_clocks peer_clk] -clock_fall -max 2 [get_ports {usb_fs usb_in[*]}]
set_output_delay -clock [get_clocks peer_clk] -min -0.25 [get_ports {usb_out[*]}]
set_output_delay -clock [get_clocks peer_clk] -max 2 [get_ports {usb_out[*]}]
set_input_delay -clock [get_clocks core_clk] -min 0.5 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_input_delay -clock [get_clocks core_clk] -max 1 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_output_delay -clock [get_clocks core_clk] -min -0.25 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
set_output_delay -clock [get_clocks core_clk] -max 1 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
