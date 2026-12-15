# SPDX-License-Identifier: MIT
# Inspection project. The measured implementation is the separate DCP flow.
create_project betty gui -part $part
add_files -norecurse [read_manifest]
add_files -fileset constrs_1 -norecurse inputs/constraints/vivado/system.xdc
set_property top $top [current_fileset]
update_compile_order -fileset sources_1
report_compile_order -fileset sources_1 -file compile_order.rpt
close_project
