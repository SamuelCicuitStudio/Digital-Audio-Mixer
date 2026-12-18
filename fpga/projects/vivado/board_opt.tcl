# SPDX-License-Identifier: MIT
# AD keeps the clock-only reference intact. Apply the physical profile
# after synthesis so the FIFO first stages are available by instance name.
open_checkpoint synth.dcp
verify_clocks
foreach xdc {prototype registered board_crossings} {
    read_xdc inputs/constraints/vivado/$xdc.xdc
}
if {[llength [get_ports]] != 187} {error "Unexpected prototype width"}
foreach port [get_ports] {
    if {[get_property PACKAGE_PIN $port] eq "" || [get_property IOSTANDARD $port] ne "LVCMOS18"} {
        error "Missing prototype constraints on $port"
    }
}
foreach b {controller converters} {
    foreach f {to_core to_peer} {
        foreach p {r w} {
            set base engine/$b/$f/$p
            set regs [get_cells -hierarchical -regexp [format {%s1_reg\[[0-3]\]} $base]]
            set src [get_cells -hierarchical -regexp [format {%s(gray_reg\[[0-3]\]|p_reg\[3\])} $base]]
            if {[llength $regs] != 4 || [llength $src] < 4} {error "Incomplete pointer $base"}
        }
    }
}
opt_design
verify_clocks
write_checkpoint -force opt.dcp
report_utilization -file opt_utilization.rpt
report_io -file opt_io.rpt
