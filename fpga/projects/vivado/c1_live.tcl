# SPDX-License-Identifier: MIT
# Run in an empty scratch directory. No device connection or bitstream.
# One sequential batch. Limit implementation to two threads on the workstation.
set_param general.maxThreads 2
set_param synth.maxThreads 1
# A route.dcp is only a physical reference after a fresh synthesis.
# A synth.dcp already contains the crossing constraints and requires the
# identical HDL, constraints, IP and build recipe from its own run.
if {$argc > 1} {error "Expected no arguments, synth.dcp or route.dcp"}
set reference ""
set restored ""
if {$argc} {
    set prior [file normalize [lindex $argv 0]]
    if {![file isfile $prior]} {error "Checkpoint not found: $prior"}
    switch [file tail $prior] {
        route.dcp {set reference $prior}
        synth.dcp {set restored $prior}
        default {error "Expected synth.dcp or route.dcp"}
    }
}
set root [file normalize [file join [file dirname [info script]] ../..]]
set stream [open $root/projects/vivado/live.f]
set inputs [split [string trim [read $stream]] "\n"]
close $stream
lappend inputs experiments/power/betty_pd_guard.v
set sources {}
foreach f $inputs {
    lappend sources [file join $root [string trim $f]]
}
lappend inputs projects/vivado/live.f projects/vivado/c1_live.tcl \
    constraints/vivado/c1-pins.xdc constraints/vivado/c1-live.xdc constraints/vivado/fx3.xdc \
    constraints/vivado/board_crossings.xdc
proc input_bytes {path} {
    set handle [open $path rb]
    set data [read $handle]
    close $handle
    return $data
}
if {[file exists build_inputs]} {error "Run in an empty scratch directory"}
foreach item $inputs {
    set item [string trim $item]
    set src [file join $root $item]
    if {$restored ne "" && [input_bytes $src] ne [input_bytes [file join [file dirname $restored] build_inputs $item]]} {
        error "Changed input for synthesis checkpoint: $item"
    }
    file mkdir [file dirname [file join build_inputs $item]]
    file copy $src [file join build_inputs $item]
}
if {$restored ne ""} {
    puts "BETTY synthesis checkpoint: $restored"
    open_checkpoint $restored
    if {[get_property PART [current_design]] ne "xc7a200tfbg484-2" ||
        [llength [get_ports]]!=116 || [llength [get_ports -quiet FX_*]]!=21} {
        error "Expected the FX3 mixer design"
    }
    report_clocks -file integrated_clocks.rpt
    report_utilization -file synth_util.rpt
    report_io -file synth_io.rpt
} else {
set_part xc7a200tfbg484-2
read_verilog $sources
set_property verilog_define {BETTY_LIVE BETTY_POWER_PREVIEW BETTY_AUX_PREVIEW BETTY_PD_LIMITS BETTY_FX3} [current_fileset]
read_xdc $root/constraints/vivado/fx3.xdc
read_xdc $root/constraints/vivado/c1-pins.xdc
read_xdc $root/constraints/vivado/c1-live.xdc
synth_design -top betty_c1_live -part xc7a200tfbg484-2 -flatten_hierarchy rebuilt
write_checkpoint -force integrated.dcp
if {[llength [get_ports]] != 116} {error "Expected 116 application pins"}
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
set_max_delay -datapath_only 7 -from [get_clocks net_rx] -to [get_clocks core]
set_max_delay -datapath_only 7 -from [get_clocks core] -to [get_clocks net_rx]
# The read-only 0F01[19] diagnostic samples RXC as asynchronous data.
# Bound just its first stage. Keep the second stage and all five IDDRs timed.
set rx_sample [get_pins -quiet {pads0_reg[19]/D}]
if {[llength $rx_sample] != 1} {error "Missing RXC diagnostic input"}
foreach stage {{pads0_reg[19]} {pads_reg[19]}} {
    set sync_cell [get_cells -quiet $stage]
    if {[llength $sync_cell] != 1 || ![get_property ASYNC_REG $sync_cell]} {
        error "Unrecognized RXC synchronizer stage: $stage"
    }
}
set_max_delay -datapath_only 7.000 -from [get_ports NET_RX_CLK] -to $rx_sample
foreach side {r w} {
    set a [get_cells -hierarchical -regexp [format {front_rx/descriptors/%s(gray_reg\[[0-2]\]|p_reg\[2\])} $side]]
    set b [get_cells -hierarchical -regexp [format {front_rx/descriptors/%s1_reg\[[0-2]\]} $side]]
    if {[llength $a]<3 || [llength $b]!=3} {error "Missing NETWORK Gray registers: $side"}
    set_bus_skew 4 -from $a -to $b
}
set_max_delay -datapath_only 7 -from [get_clocks fx_clk] -to [get_clocks core]
set_max_delay -datapath_only 7 -from [get_clocks core] -to [get_clocks fx_clk]
foreach fifo {from_fx3 to_fx3} {
    foreach side {r w} {
        set a [get_cells -hierarchical -regexp [format {engine/computer/%s/%s(gray_reg\[[0-5]\]|p_reg\[5\])} $fifo $side]]
        set b [get_cells -hierarchical -regexp [format {engine/computer/%s/%s1_reg\[[0-5]\]} $fifo $side]]
        if {[llength $a]<6 || [llength $b]!=6} {error "Missing FX3 Gray registers: $fifo $side"}
        set_bus_skew 4 -from $a -to $b
    }
}
report_clocks -file integrated_clocks.rpt
report_utilization -file synth_util.rpt
report_io -file synth_io.rpt
write_checkpoint -force synth.dcp
}
report_timing_summary -max_paths 4 -file synth_timing.rpt
report_timing -max_paths 40 -slack_lesser_than 0 -file synth_violations.rpt
opt_design
if {$reference ne ""} {
    puts "BETTY incremental route reference: $reference"
    read_checkpoint -incremental $reference
}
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
if {$reference ne ""} {report_incremental_reuse -file incremental_reuse.rpt}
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
puts "PASS BETTY live mixer with FX3 USB audio"
