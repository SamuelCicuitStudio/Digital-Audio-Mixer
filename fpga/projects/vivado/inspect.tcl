# SPDX-License-Identifier: MIT
# Inspect the placed design before spending time on a full route.
open_checkpoint place.dcp
verify_clocks
report_high_fanout_nets -max_nets 50 -file place_fanout.rpt
report_utilization -hierarchical -hierarchical_depth 3 -file place_hierarchy.rpt
report_clock_interaction -file place_interaction.rpt
report_io -file place_io.rpt
report_timing -from [get_clocks core_clk] -to [get_clocks core_clk] \
    -delay_type max -max_paths 20 -file place_core_max.rpt
set paths [get_timing_paths -from [get_clocks core_clk] -to [get_clocks core_clk] \
    -delay_type max -nworst 1 -max_paths 250000 -slack_lesser_than 0]
set out [open place_core_max.tsv w]
puts $out "start\tend\tslack_ns"
foreach path $paths {
    puts $out "[get_property STARTPOINT_PIN $path]\t[get_property ENDPOINT_PIN $path]\t[get_property SLACK $path]"
}
close $out
unset paths
report_cdc -details -file place_cdc.rpt
# Final diagnostic only. Do not save exceptions in the placed design.
set_clock_groups -asynchronous -group [get_clocks core_clk] \
    -group [get_clocks converter_clk] -group [get_clocks peer_clk]
report_cdc -details -file place_cdc_independent.rpt
