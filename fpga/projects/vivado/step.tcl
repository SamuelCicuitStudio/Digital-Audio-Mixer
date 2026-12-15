# SPDX-License-Identifier: MIT
# One process per step. Run inside an isolated build directory via build.ps1.
set scripts [file dirname [file normalize [info script]]]
set part xc7a200tfbg484-2
set top betty_system

proc verify_clocks {} {
    if {[llength [get_clocks]] != 3} {error "Expected three clocks"}
    foreach {name period} {core_clk 8 converter_clk 20 peer_clk 20} {
        set clock [get_clocks -quiet $name]
        if {[llength $clock] != 1 || [get_property PERIOD $clock] != $period} {
            error "Missing or unexpected clock $name"
        }
    }
}

proc read_manifest {} {
    set f [open inputs/simulation/system.f r]
    set sources {}
    while {[gets $f line] >= 0} {
        if {[string match "rtl/*" $line]} {lappend sources [file normalize inputs/$line]}
    }
    close $f
    return $sources
}

proc run_step {stage threads} {
    global scripts part top
    if {[version -short] ne "2025.2"} {error "Expected Vivado 2025.2"}
    set_param general.maxThreads $threads
    puts "BETTY begin $stage part=$part top=$top threads=[get_param general.maxThreads]"
    set start [clock seconds]
    source [file join $scripts $stage.tcl]
    puts "BETTY complete $stage seconds=[expr {[clock seconds] - $start}]"
}
if {[catch {run_step {*}$argv} message options]} {
    puts stderr "BETTY failure: [dict get $options -errorinfo]"
    exit 1
}
exit 0
