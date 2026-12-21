# SPDX-License-Identifier: MIT
# Run in an empty scratch directory. No device connection or bitstream.
# One sequential batch. Limit implementation to two threads on the workstation.
set_param general.maxThreads 2
set_param synth.maxThreads 1
# A prior synth.dcp from the same RTL and XDC includes all crossing guards.
# Discard placement and routing completely when retrying implementation.
if {$argc > 1} {error "Expected zero arguments or a matching synthesis checkpoint"}
if {$argc == 1} {
    set restored [file normalize [lindex $argv 0]]
    if {[file tail $restored] ne "synth.dcp" || ![file isfile $restored]} {
        error "Expected the live C1 synth.dcp before opt_design"
    }
    puts "BETTY synthesis checkpoint: $restored"
    open_checkpoint $restored
    if {[get_property PART [current_design]] ne "xc7a200tfbg484-2" ||
        [llength [get_ports]]!=102 || [llength [get_ports -quiet PCIE_*]]!=7 ||
        [llength [get_cells -quiet native/endpoint]]!=1} {
        error "Expected the combined C1 endpoint design"
    }
    report_clocks -file integrated_clocks.rpt
    report_utilization -file synth_util.rpt
    report_io -file synth_io.rpt
} else {
set root [file normalize [file join [file dirname [info script]] ../..]]
set stream [open $root/projects/vivado/live.f]
set sources {}
foreach f [split [string trim [read $stream]] "\n"] {
    lappend sources [file join $root [string trim $f]]
}
close $stream
# The only implementation build includes the physical endpoint. Generate
# the reusable IP with endpoint.tcl first. No bitstream is requested.
set xci [file normalize [file join $root build pc betty_xdma betty_xdma.xci]]
if {![file exists [file rootname $xci].dcp]} {error "Run endpoint.tcl in fpga/build/pc first"}
set_part xc7a200tfbg484-2
read_ip $xci
lappend sources $root/experiments/power/betty_pd_guard.v \
    $root/rtl/audio_interfaces/pcie_audio.v $root/projects/vivado/betty_pcie_port.v
read_verilog $sources
set_property verilog_define {BETTY_LIVE BETTY_POWER_PREVIEW BETTY_AUX_PREVIEW BETTY_PD_LIMITS BETTY_PCIE} [current_fileset]
read_xdc $root/constraints/vivado/c1-pins.xdc
read_xdc $root/constraints/vivado/c1-live.xdc
read_xdc $root/constraints/vivado/pcie.xdc
synth_design -top betty_c1_live -part xc7a200tfbg484-2 -flatten_hierarchy rebuilt
write_checkpoint -force integrated.dcp
if {[llength [get_ports]] != 102} {error "Expected 96 application and six GTP pins"}
foreach p [get_ports] {
    if {[string match PCIE_* $p] && $p ne "PCIE_PERST_N"} {
        if {[get_property PACKAGE_PIN $p] eq ""} {error "Unassigned GTP pin $p"}
        continue
    }
    if {[get_property PACKAGE_PIN $p] eq "" || [get_property IOSTANDARD $p] ne "LVCMOS18"} {
        error "Pin mismatch $p"
    }
}
# Reuse all eight FIFO pointer skew guards. Only the core clock name differs.
set stream [open $root/constraints/vivado/board_crossings.xdc]
set constraints [string map {core_clk core} [read $stream]]
close $stream
eval $constraints
# Bounded crossings in both directions, including the FIFO data paths.
set hostclk [lsort -unique [get_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ native/audio/alive_reg*/C}]]]
report_clocks -file integrated_clocks.rpt
if {[llength $hostclk]!=1} {error "Missing or ambiguous endpoint user clock: $hostclk"}
set_max_delay -datapath_only 7 -from $hostclk -to [get_clocks core]
set_max_delay -datapath_only 7 -from [get_clocks core] -to $hostclk
foreach fifo {from_pc to_pc} {
    foreach side {r w} {
        set a [get_cells -hierarchical -regexp [format {native/audio/%s/%s(gray_reg\[[0-7]\]|p_reg\[7\])} $fifo $side]]
        set b [get_cells -hierarchical -regexp [format {native/audio/%s/%s1_reg\[[0-7]\]} $fifo $side]]
        if {[llength $a]<8 || [llength $b]!=8} {error "Missing Gray registers: $fifo $side"}
        set_bus_skew 4 -from $a -to $b
    }
}
report_utilization -file synth_util.rpt
report_io -file synth_io.rpt
write_checkpoint -force synth.dcp
}
report_timing_summary -max_paths 4 -file synth_timing.rpt
report_timing -max_paths 40 -slack_lesser_than 0 -file synth_violations.rpt
opt_design
place_design -directive Explore
phys_opt_design -directive AggressiveExplore
report_timing_summary -file placed.rpt
write_checkpoint -force placed.dcp
route_design -directive Explore
write_checkpoint -force routed_initial.dcp
if {[get_property SLACK [get_timing_paths -delay_type max -max_paths 1]] < 0} {
    phys_opt_design -directive AggressiveExplore
    # Re-evaluate physical changes in the new critical region. Keep the
    # better checkpoint when the second pass does not improve setup.
    set first [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
    if {$first < 0} {
        write_checkpoint -force route_pass1.dcp
        phys_opt_design -directive Explore
        if {[get_property SLACK [get_timing_paths -delay_type max -max_paths 1]] < $first} {
            close_design
            open_checkpoint route_pass1.dcp
        }
    }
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
puts "PASS BETTY live mixer with native PCIe"
