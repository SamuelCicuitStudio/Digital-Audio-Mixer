# SPDX-License-Identifier: MIT
create_project betty gui -part $part
add_files -norecurse [concat [read_manifest] [list inputs/projects/vivado/betty_prototype.v]]
foreach name {system prototype registered board_crossings} {
    add_files -fileset constrs_1 -norecurse inputs/constraints/vivado/$name.xdc
}
set_property USED_IN_SYNTHESIS false [get_files *board_crossings.xdc]
set_property top betty_prototype [current_fileset]
update_compile_order -fileset sources_1
report_compile_order -fileset sources_1 -file compile_order.rpt
close_project
