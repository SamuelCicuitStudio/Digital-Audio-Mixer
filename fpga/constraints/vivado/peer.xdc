# SPDX-License-Identifier: MIT
# Parallel peer reference phase +2.50 ns +/-0.10 ns relative to clk.
# Input arrivals = phase + 0.50..1.00 ns, including trace skew.
# Output setup = 1.00 - earliest phase, hold delay = -0.25 - latest phase.
# Override both edges of only the core interface on the frozen AE route.
set_input_delay -clock [get_clocks core_clk] -min 2.90 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_input_delay -clock [get_clocks core_clk] -max 3.60 [get_ports {attached rst tick heartbeat mute rx_valid rx_data[*] network_up host_session link_in[*] wr addr[*] data[*] write last mgmt_byte[*] consume}]
set_output_delay -clock [get_clocks core_clk] -min -2.85 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
set_output_delay -clock [get_clocks core_clk] -max -1.40 [get_ports {usb_enabled audio_ready tx_valid tx_data[*] link_out[*] status[*] writable management mgmt_last mgmt_head[*]}]
