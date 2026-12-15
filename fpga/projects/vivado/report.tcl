# SPDX-License-Identifier: MIT
open_checkpoint route.dcp
verify_clocks
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} {error "Invalid routed checkpoint"}
report_clocks -file clocks.rpt
report_io -file io.rpt
report_utilization -file utilization.rpt
report_utilization -hierarchical -hierarchical_depth 3 -file hierarchy.rpt
report_control_sets -file control_sets.rpt
report_high_fanout_nets -file fanout.rpt
report_clock_interaction -file interaction.rpt
check_timing -verbose -file coverage.rpt
report_methodology -file methodology.rpt
report_timing_summary -delay_type min_max -report_unconstrained -check_timing_verbose \
    -max_paths 10 -file timing.rpt
foreach type {max min} {
    report_timing -from [get_clocks core_clk] -to [get_clocks core_clk] \
        -delay_type $type -max_paths 20 -file core_$type.rpt
    # One record per failing core endpoint. Keep this separate from the
    # clock-pair summary, which also includes cross-domain paths.
    set paths [get_timing_paths -from [get_clocks core_clk] -to [get_clocks core_clk] \
        -delay_type $type -nworst 1 -max_paths 250000 -slack_lesser_than 0]
    set out [open core_$type.tsv w]
    puts $out "start\tend\tslack_ns"
    foreach path $paths {
        puts $out "[get_property STARTPOINT_PIN $path]\t[get_property ENDPOINT_PIN $path]\t[get_property SLACK $path]"
    }
    close $out
    unset paths
}
report_drc -file drc.rpt
report_cdc -details -file cdc.rpt
# A second structural diagnostic treats the three external sources as independent.
# Run last, in memory only. Never use this exception to build or sign off timing.
set_clock_groups -asynchronous -group [get_clocks core_clk] \
    -group [get_clocks converter_clk] -group [get_clocks peer_clk]
report_cdc -details -file cdc_independent.rpt
