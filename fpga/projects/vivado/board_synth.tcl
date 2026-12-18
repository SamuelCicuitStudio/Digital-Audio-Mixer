# SPDX-License-Identifier: MIT
read_verilog [concat [read_manifest] [list inputs/projects/vivado/betty_prototype.v]]
read_xdc inputs/constraints/vivado/system.xdc
synth_design -top betty_prototype -part $part
verify_clocks
write_checkpoint -force synth.dcp
report_utilization -file synth_utilization.rpt
report_clocks -file synth_clocks.rpt
