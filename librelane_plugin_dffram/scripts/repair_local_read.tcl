# SPDX-License-Identifier: Apache-2.0
# Always measure a newly opened DEF, including on the first (unmodified) pass.
source [file join $::env(SCRIPTS_DIR) openroad common io.tcl]
read_lefs
read_def $::env(DFFRAM_ROUTE_DEF)
if {[[ord::get_db_block] getName] ne $::env(DESIGN_NAME)} {
    error "Wrong design in the detailed route"
}
check_placement -verbose
if {[llength [info commands design_is_routed]] && ![design_is_routed]} {
    error "The reopened route is disconnected"
}

set report [file join $::env(DFFRAM_AUDIT_DIR) antenna.rpt]
check_antennas -report_file $report
# Only run the full routing DRC on candidates that pass the antenna check.
if {![file size $report]} {
    set drc [file join $::env(DFFRAM_AUDIT_DIR) route.drc]
    drt::check_drc -output_file $drc
    if {![file size $drc]} {
        write_db $::env(SAVE_ODB)
        write_def $::env(SAVE_DEF)
    }
}
