# SPDX-License-Identifier: MIT
# Offline inspection only. Run from a completed C1 implementation folder.
# Read the implemented connections, including inversions absorbed into BELs.
set_param general.maxThreads 1
open_checkpoint route.dcp
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} {
    error "Inspect only a completely routed endpoint"
}
set prefix native/endpoint/inst/betty_xdma_pcie2_to_pcie3_wrapper_i/
set pipe ${prefix}pcie2_ip_i/inst/inst/gt_top_i/pipe_wrapper_i/pipe_clock_int.pipe_clock_i
set mux [get_cells -quiet $pipe/pclk_i1_bufgctrl.pclk_i1]
if {[llength $mux] != 1 || [get_property REF_NAME $mux] ne "BUFGCTRL"} {
    error "PIPE clock mux changed. Recheck the IP and the CDC report."
}
set out [open pcie_paths.tsv w]
puts $out "kind\tcell\tprimitive\tpin\tinverted\tnet_type\tdriver\tdriver_primitive\tinit"
proc property_or_dash {obj prop} {
    if {[lsearch -exact [list_property $obj] $prop] < 0} {return "-"}
    return [get_property $prop $obj]
}
proc inspect_inputs {kind cell} {
    global out
    foreach pin [get_pins -of_objects $cell -filter {DIRECTION == IN}] {
        set name [get_property REF_PIN_NAME $pin]
        set inv [property_or_dash $cell IS_${name}_INVERTED]
        set net [get_nets -quiet -of_objects $pin]
        if {[llength $net] != 1} {error "Review connection of $pin"}
        set type [get_property TYPE $net]
        set source "-"
        set primitive "-"
        set init "-"
        if {$type ni {POWER GROUND}} {
            set driver [get_pins -quiet -leaf -of_objects $net -filter {DIRECTION == OUT}]
            if {[llength $driver] == 1} {
                set source [get_property NAME $driver]
                set origin [get_cells -of_objects $driver]
                set primitive [get_property REF_NAME $origin]
                set init [property_or_dash $origin INIT]
            } else {
                set source [get_ports -quiet -of_objects $net]
            }
        }
        puts $out [join [list $kind $cell [get_property REF_NAME $cell] $name $inv $type $source $primitive $init] "\t"]
    }
}
inspect_inputs clock_mux $mux
set sel [get_cells $pipe/pclk_sel_reg]
inspect_inputs select $sel
set inverter [get_cells -quiet $pipe/pclk_i1_bufgctrl.pclk_i1_i_1]
if {[llength $inverter]} {inspect_inputs inverter $inverter}
foreach stage {1 2} {
    set sync [get_cells -quiet [format {%s/pclk_sel_reg%d_reg[0]} $pipe $stage]]
    if {[llength $sync] != 1 || ![get_property ASYNC_REG $sync]} {
        error "Check PIPE clock selection synchronizer $stage"
    }
    inspect_inputs sync$stage $sync
}
set handle [open live_methodology.rpt]
set methodology [read $handle]
close $handle
set paths 0
foreach line [split $methodology "\n"] {
    if {![regexp {^LUT cell ([^,]+), .*drives asynchronous preset/clear pin\(s\) ([^,]+),} $line all src dst]} {
        continue
    }
    if {[string first $prefix $src] != 0 || [string first $prefix $dst] != 0} {
        error "Unexpected reset path outside the endpoint"
    }
    set origin [get_cells -quiet $src]
    set target [get_cells -quiet -of_objects [get_pins -quiet $dst]]
    if {[llength $origin] != 1 || [llength $target] != 1} {error "Missing LUTAR path $src -> $dst"}
    incr paths
    inspect_inputs reset_lut$paths $origin
    inspect_inputs reset_sink$paths $target
}
close $out
puts "Inspected PIPE selector and $paths generated asynchronous reset paths. Physical review remains open."
