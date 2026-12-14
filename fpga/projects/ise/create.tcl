# SPDX-License-Identifier: MIT
# Run xtclsh create.tcl [foundations] from projects/ise in a clean checkout.
set name betty
if {$argc == 1 && [lindex $argv 0] eq "foundations"} {
    set name foundations
} elseif {$argc != 0} {
    error "Usage: xtclsh create.tcl [foundations]"
}
if {[file exists $name.xise]} {error "Refusing to overwrite an existing project"}
project new $name.xise
project set family Artix7
project set device xc7a200t
project set package fbg484
project set speed -2
project set "Preferred Language" Verilog
project set "Synthesis Tool" "XST (VHDL/Verilog)"
foreach file [lsort [glob ../../rtl/dsp/arithmetic/*.v]] {
    xfile add $file
}
if {$name eq "foundations"} {
    foreach file [lsort [glob ../../rtl/dsp/filters/*.v ../../rtl/dsp/analysis/*.v]] {
        xfile add $file
    }
    xfile add ../../rtl/top/betty_foundations.v
    xfile add ../../constraints/ise/probe.ucf
    project set top betty_foundations
} else {
    xfile add ../../rtl/top/betty_dsp_probe.v
    xfile add ../../rtl/top/betty_probe.v
    xfile add ../../constraints/ise/probe.ucf
    xfile add ../../simulation/unit/tb_probe.v -view Simulation
    project set top betty_probe
}
project close
