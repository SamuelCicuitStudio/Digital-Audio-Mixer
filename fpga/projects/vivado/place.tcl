# SPDX-License-Identifier: MIT
open_checkpoint opt.dcp
verify_clocks
place_design
if {![report_route_status -boolean_check PLACED_FULLY]} {error "Incomplete placement"}
write_checkpoint -force place.dcp
report_utilization -file place_utilization.rpt
report_timing_summary -delay_type min_max -file place_timing.rpt
