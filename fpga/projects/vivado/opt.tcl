# SPDX-License-Identifier: MIT
open_checkpoint synth.dcp
verify_clocks
opt_design
write_checkpoint -force opt.dcp
report_utilization -file opt_utilization.rpt
