# SPDX-License-Identifier: MIT
# Read-only C3 HOST lane review. Run in batch with -tclargs <placed.dcp
# or route.dcp> from a scratch directory. Only routed slack is final.
if {$argc != 1} {error "Expected one implemented checkpoint"}
set_param general.maxThreads 1
open_checkpoint [file normalize [lindex $argv 0]]

proc host_one {objects label} {
    if {[llength $objects] != 1} {error "$label expected one object, found $objects"}
    return [lindex $objects 0]
}

proc host_source {sink} {
    set segments [get_nets -segments -of_objects $sink]
    set driver [host_one [get_pins -leaf -of_objects $segments -filter {DIRECTION == OUT}] "$sink driver"]
    return [host_one [get_cells -of_objects $driver] "$sink source"]
}

foreach signal {USB_REC0 USB_REC1} {
    set port [host_one [get_ports $signal] $signal]
    set buffer [host_source $port]
    if {[get_property REF_NAME $buffer] ne "OBUF"} {error "$signal missing output buffer"}
    set input [host_one [get_pins -of_objects $buffer -filter {REF_PIN_NAME == I}] "$signal data"]
    set driver [host_source $input]
    set kind [get_property REF_NAME $driver]
    if {$signal eq "USB_REC1"} {
        if {$kind ne "GND"} {error "Reserved HOST lane is driven by $driver ($kind)"}
        puts "HOST $signal is held low by $driver"
        continue
    }
    set site [get_property LOC $driver]
    if {![string match FD* $kind] || ![string match OLOGIC* $site]} {
        error "HOST stereo needs an output register in OLOGIC, found $driver ($kind) at $site"
    }
    foreach type {max min} {
        set path [host_one [get_timing_paths -to $port -delay_type $type -max_paths 1] "$signal $type"]
        set slack [get_property SLACK $path]
        if {![string is double -strict $slack] || abs($slack) == Inf} {
            error "$signal $type timing is unconstrained"
        }
        puts "HOST $signal $driver ($kind) at $site, $type slack $slack ns"
        if {$slack < 0} {error "$signal $type timing failed"}
    }
}
