# SPDX-License-Identifier: MIT
open_checkpoint place.dcp
verify_clocks
if {[catch {route_design -directive RuntimeOptimized} failure]} {
    # Preserve diagnostic evidence without marking a partial route as reusable.
    catch {report_route_status -file failed_route_status.rpt}
    catch {write_checkpoint -force failed_route.dcp}
    error $failure
}
report_route_status -file route_status.rpt
if {![report_route_status -boolean_check ROUTED_FULLY] ||
    [report_route_status -boolean_check ERRORS_IN_ROUTES]} {
    write_checkpoint -force failed_route.dcp
    error "Routing incomplete or inconsistent. Inspect route_status.rpt"
}
write_checkpoint -force route.dcp
