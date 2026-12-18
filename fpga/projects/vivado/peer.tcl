# SPDX-License-Identifier: MIT
# Evaluate the external reference on the exact routed netlist, without a
# placement or routing change. The parent checkpoint is read only.
open_checkpoint ../route.dcp
verify_clocks
read_xdc peer.xdc
verify_clocks
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} {error "Bad parent route"}
write_checkpoint -force route.dcp
report_route_status -file route_status.rpt
report_bus_skew -file skew.rpt
report_exceptions -coverage -file exceptions.rpt
set incoming [get_ports -filter {DIRECTION == IN && NAME != clk && NAME != usb_clk && NAME != adc_clk}]
foreach type {min max} {
    foreach {group endpoints count} [list in $incoming 104 out [all_outputs] 80] {
        if {$group eq "in"} {
            set paths [get_timing_paths -delay_type $type -from $endpoints -max_paths 20000 -nworst 1]
        } else {
            set paths [get_timing_paths -delay_type $type -to $endpoints -max_paths 20000 -nworst 1]
        }
        set file [open ${group}_$type.tsv w]
        foreach path $paths {
            puts $file "[get_property STARTPOINT_PIN $path]\t[get_property ENDPOINT_PIN $path]\t[get_property SLACK $path]"
        }
        close $file
    }
}
close_design
