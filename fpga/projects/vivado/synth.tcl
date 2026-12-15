# SPDX-License-Identifier: MIT
read_verilog [read_manifest]
read_xdc inputs/constraints/vivado/system.xdc
synth_design -top $top -part $part
verify_clocks
write_checkpoint -force synth.dcp
report_utilization -file synth_utilization.rpt
report_clocks -file synth_clocks.rpt
