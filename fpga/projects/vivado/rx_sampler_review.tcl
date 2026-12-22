# SPDX-License-Identifier: MIT
# Review a routed checkpoint in memory. Do not save changes or produce a bitstream.
set_param general.maxThreads 2
if {$argc != 1} {error "Expected the path to a C3 routed checkpoint"}
set checkpoint [file normalize [lindex $argv 0]]
if {![file isfile $checkpoint] || [file exists rx_before.rpt]} {
    error "Use an existing checkpoint and a fresh review folder"
}
open_checkpoint $checkpoint
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} {error "Incomplete route"}

proc only_one {items name} {
    if {[llength $items] != 1} {error "Expected one $name, got $items"}
    return [lindex $items 0]
}
proc rx_metric {start end type} {
    set path [only_one [get_timing_paths -quiet -from $start -to $end -delay_type $type -max_paths 1] "$type timing path from $start to $end"]
    return [list [get_property REQUIREMENT $path] [get_property SLACK $path]]
}
proc rx_controls {} {
    set result {}
    foreach type {max min} {
        set launch [only_one [get_pins {pads0_reg[19]/C}] "first stage clock"]
        set capture [only_one [get_pins {pads_reg[19]/D}] "second stage input"]
        dict set result second_stage/$type [rx_metric $launch $capture $type]
        foreach i {0 1 2 3 4} {
            set name [expr {$i == 4 ? "NET_RX_CTRL" : "NET_RX_D$i"}]
            set capture [only_one [get_pins [format {front_rx/input_ddr[%d].capture/D} $i]] "$name IDDR"]
            dict set result $name/$type [rx_metric [get_ports $name] $capture $type]
        }
    }
    return $result
}

set pad [only_one [get_ports NET_RX_CLK] RXC]
set first [only_one [get_pins {pads0_reg[19]/D}] sampler]
foreach stage {{pads0_reg[19]} {pads_reg[19]}} {
    set cell [only_one [get_cells $stage] $stage]
    if {![get_property ASYNC_REG $cell]} {error "Missing synchronizer attribute on $stage"}
}
set controls [rx_controls]
set before [rx_metric $pad $first min]
report_timing -from $pad -to $first -delay_type min_max -file rx_before.rpt
# 0F01 bit 19 samples a raw clock level. There is no phase contract to CORE_CLK.
# Bound only the asynchronous input to the first stage, like the other pad samples.
set_max_delay -datapath_only 7.000 -from $pad -to $first
set after [rx_metric $pad $first max]
if {[lindex $after 0] != 7.0 || [lindex $after 1] < 0} {error "Unmet sampler delay bound: $after"}
if {$controls ne [rx_controls]} {error "Second stage or packet capture timing changed"}
report_timing -from $pad -to $first -delay_type min_max -file rx_after.rpt
set remaining [get_timing_paths -quiet -from $pad -to $first -delay_type min]
foreach path $remaining {
    report_property $path
}
report_timing_summary -report_unconstrained -max_paths 10 -file review_timing.rpt
puts "RXC review only. Previous hold $before, bounded data path $after, unchanged controls $controls"
foreach path $remaining {
    # Vivado 2025.2 returns the excluded min path without a SLACK property.
    if {[get_property EXCEPTION $path] ne "False Path" ||
        [get_property -quiet SLACK $path] ne ""} {
        error "RXC still has a synchronous hold check on the first stage"
    }
}
