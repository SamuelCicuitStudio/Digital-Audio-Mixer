# SPDX-License-Identifier: MIT
# Run in an empty scratch directory. No device connection or bitstream.
set_param general.maxThreads 1
set_param synth.maxThreads 1
set root [file normalize [file join [file dirname [info script]] ../..]]
set stream [open $root/projects/vivado/live.f]
set sources {}
foreach f [split [string trim [read $stream]] "\n"] {
    lappend sources [file join $root [string trim $f]]
}
close $stream
read_verilog $sources
set_property verilog_define {BETTY_LIVE BETTY_POWER_PREVIEW BETTY_AUX_PREVIEW} [current_fileset]
read_xdc $root/constraints/vivado/c1-pins.xdc
read_xdc $root/constraints/vivado/c1-live.xdc
synth_design -top betty_c1_live -part xc7a200tfbg484-2 -flatten_hierarchy rebuilt
if {[llength [get_ports]] != 95} {error "Expected 95 application pins"}
foreach p [get_ports] {
    if {[get_property PACKAGE_PIN $p] eq "" || [get_property IOSTANDARD $p] ne "LVCMOS18"} {
        error "Pin mismatch $p"
    }
}
# Reuse all eight FIFO pointer skew guards. Only the core clock name differs.
set stream [open $root/constraints/vivado/board_crossings.xdc]
set constraints [string map {core_clk core} [read $stream]]
close $stream
eval $constraints
report_utilization -file synth_util.rpt
report_io -file synth_io.rpt
write_checkpoint -force synth.dcp
report_timing_summary -max_paths 4 -file synth_timing.rpt
report_timing -max_paths 40 -slack_lesser_than 0 -file synth_violations.rpt
opt_design
place_design
phys_opt_design
report_timing_summary -file placed.rpt
write_checkpoint -force placed.dcp
route_design
write_checkpoint -force routed_initial.dcp
if {[get_property SLACK [get_timing_paths -delay_type max -max_paths 1]] < 0} {
    phys_opt_design -directive AggressiveExplore
}
if {[get_property SLACK [get_timing_paths -delay_type min -max_paths 1]] < 0} {
    phys_opt_design -directive ExploreWithHoldFix
}
write_checkpoint -force route.dcp
report_utilization -file live_util.rpt
report_utilization -hierarchical -hierarchical_depth 3 -file hierarchy.rpt
report_io -file live_io.rpt
report_route_status -file live_route.rpt
report_drc -file live_drc.rpt
report_bus_skew -file live_skew.rpt
report_cdc -details -file live_cdc.rpt
check_timing -verbose -file live_coverage.rpt
report_methodology -file live_methodology.rpt
report_clock_interaction -file live_clocks.rpt
report_timing_summary -report_unconstrained -max_paths 6 -file live_timing.rpt
report_timing -slack_lesser_than 0 -max_paths 80 -file failures.rpt
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} { error "Incomplete live route" }
if {[llength [get_drc_violations -quiet -filter {SEVERITY == Error}]]} {error "Live C1 DRC failure"}
foreach kind {max min} {
    set slack [get_property SLACK [get_timing_paths -delay_type $kind -max_paths 1]]
    if {$slack < 0} {error "Live C1 $kind timing failure $slack"}
}
puts "PASS C1 live local route"
