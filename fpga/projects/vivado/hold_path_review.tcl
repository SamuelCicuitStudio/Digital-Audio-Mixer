# SPDX-License-Identifier: MIT
# Read-only review of a routed C1 checkpoint. Run in a new scratch directory.
if {$argc != 1} {error "Expected one routed checkpoint"}
set_param general.maxThreads 1
open_checkpoint [file normalize [lindex $argv 0]]
report_timing_summary -delay_type min -max_paths 10 -file hold_paths.rpt
report_timing -delay_type min -max_paths 10 -input_pins -file hold_detail.rpt
puts "PASS Read-only C1 hold-path reports"
