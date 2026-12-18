# SPDX-License-Identifier: MIT
# Alternate placement from the same optimized checkpoint. Keep the default
# placement available as a separate control with all clock targets intact.
open_checkpoint opt.dcp
verify_clocks
place_design -directive AltSpreadLogic_high
if {![report_route_status -boolean_check PLACED_FULLY]} {error "Incomplete placement"}
report_design_analysis -congestion -file spread_congestion.rpt
phys_opt_design -directive ExploreWithHoldFix
verify_clocks
write_checkpoint -force place.dcp
report_utilization -file place_utilization.rpt
report_timing_summary -delay_type min_max -report_unconstrained -file place_timing.rpt
