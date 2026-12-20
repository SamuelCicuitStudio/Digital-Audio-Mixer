# SPDX-License-Identifier: MIT
# Run in a scratch directory. No programming image or programming actions.
set_param general.maxThreads 1
set root [file normalize [file join [file dirname [info script]] ../..]]
read_verilog [file join $root projects vivado betty_c1_pins.v]
read_xdc [file join $root constraints vivado c1-pins.xdc]
synth_design -top betty_c1_pins -part xc7a200tfbg484-2
if {[llength [get_ports]] != 95} { error "Incomplete pin review" }
foreach port [get_ports] {
    if {[get_property PACKAGE_PIN $port] eq "" || [get_property IOSTANDARD $port] ne "LVCMOS18"} {
        error "Missing or inconsistent pin on $port"
    }
}
opt_design
place_design
route_design
report_io -file c1_io.rpt
report_route_status -file c1_route.rpt
report_drc -file c1_drc.rpt
report_timing_summary -report_unconstrained -file c1_timing.rpt
if {[llength [get_drc_violations -quiet -filter {SEVERITY == Error}]]} { error "C1 DRC error" }
puts "PASS C1 diagnostic pin placement only"
