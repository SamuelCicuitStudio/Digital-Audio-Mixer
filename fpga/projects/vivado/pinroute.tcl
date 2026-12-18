# SPDX-License-Identifier: MIT
source [file join $scripts explore.tcl]
report_bus_skew -file skew.rpt
report_exceptions -coverage -file exceptions.rpt
report_timing -from [get_ports -filter {DIRECTION == IN && NAME != clk && NAME != usb_clk && NAME != adc_clk}] -max_paths 20 -file incoming.rpt
report_timing -to [all_outputs] -max_paths 20 -file outgoing.rpt
