# SPDX-License-Identifier: Apache-2.0
# Run in an empty report directory with ROUTED_ODB set to the saved macro.
read_db $::env(ROUTED_ODB)
check_placement -verbose
set connected [design_is_routed]
puts "DESIGN_IS_ROUTED $connected"
set box [[ord::get_db_block] getDieArea]
puts "DIE [ord::dbu_to_microns [$box dx]] [ord::dbu_to_microns [$box dy]]"
drt::check_drc -output_file independent.drc -marker_name audit
check_antennas -report_file antenna.rpt
if {!$connected || ![file exists independent.drc] || [file size independent.drc] != 0} {
    error "The saved routed design failed connectivity or independent routing DRC"
}
