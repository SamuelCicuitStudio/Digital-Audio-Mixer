# SPDX-License-Identifier: MIT
# Re-time the frozen routed prototype. No implementation or hardware access.
set_param general.maxThreads 4
if {[catch {
    open_checkpoint ../peer2500/route.dcp
    if {![report_route_status -boolean_check ROUTED_FULLY]} {error "Parent not routed"}
    foreach {rate ns} {96 40.690 48 81.380} {
        file mkdir $rate
        foreach {name pin} {converter_clk adc_clk peer_clk usb_clk} {
            create_clock -name $name -period $ns [get_ports $pin]
            # Same-name replacement retains the checkpoint's four datapath limits.
        }
        # ns. Each data budget includes an extra 0.50 ns edge allowance.
        foreach {clock ports lo hi} {
            converter_clk {adc_in[*]} -1.00 16.75
            peer_clk {usb_in[*]} 5.25 19.50
            converter_clk adc_fs -0.50 3.00
            peer_clk usb_fs -0.50 3.00
        } {
            set_input_delay -clock [get_clocks $clock] -clock_fall -min $lo [get_ports $ports]
            set_input_delay -clock [get_clocks $clock] -clock_fall -max $hi [get_ports $ports]
        }
        foreach {clock ports lo hi} {
            converter_clk {dac_out[*]} -6.00 11.75
            peer_clk {usb_out[*]} -1.50 12.00
        } {
            set_output_delay -clock [get_clocks $clock] -min $lo [get_ports $ports]
            set_output_delay -clock [get_clocks $clock] -max $hi [get_ports $ports]
        }
        report_clocks -file $rate/clocks.rpt
        report_timing_summary -delay_type min_max -check_timing_verbose -report_unconstrained -file $rate/timing.rpt
        report_bus_skew -file $rate/skew.rpt
        report_exceptions -coverage -file $rate/exceptions.rpt
        set table [open $rate/ports.tsv w]
        foreach port [get_ports {adc_in[*] adc_fs usb_in[*] usb_fs dac_out[*] usb_out[*]}] {
            foreach type {min max} {
                if {[get_property DIRECTION $port] eq "IN"} {
                    set path [get_timing_paths -from $port -delay_type $type -max_paths 1]
                } else {
                    set path [get_timing_paths -to $port -delay_type $type -max_paths 1]
                }
                if {[llength $path]!=1} {error "Missing path $port"}
                puts $table "$port\t$type\t[get_property SLACK $path]"
            }
        }
        close $table
        puts "Completed audio rate $rate"
    }
} msg opts]} {
    puts stderr [dict get $opts -errorinfo]
    exit 1
}
exit 0
