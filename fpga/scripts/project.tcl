# SPDX-License-Identifier: MIT
# Run in projects/ise with xtclsh ../../scripts/project.tcl strip
# Builds project metadata from the integration manifest without launching a GUI.
if {$argc != 1} {error "Expected one design name"}
set name [lindex $argv 0]
if {![regexp {^[a-z][a-z0-9_]*$} $name]} {error "Invalid design name"}
if {[file exists $name.xise]} {error "Project already exists"}
set input [open ../../simulation/$name.f r]
project new $name.xise
project set family Artix7
project set device xc7a200t
project set package fbg484
project set speed -2
project set "Preferred Language" Verilog
project set "Synthesis Tool" "XST (VHDL/Verilog)"
while {[gets $input line]>=0} {
    if {[string match "rtl/*" $line]} {xfile add ../../$line}
}
close $input
if {$name eq "system"} {
    xfile add ../../constraints/ise/system.ucf
} else {
    xfile add ../../constraints/ise/probe.ucf
}
project set top betty_$name
project close
