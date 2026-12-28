# SPDX-License-Identifier: Apache-2.0
# One fresh OpenSTA process per PVT and RC combination.
read_liberty $::env(LIBERTY)
read_verilog $::env(NETLIST)
link_design $::env(TOP)
read_sdc $::env(SDC)
read_spef $::env(SPEF)
report_parasitic_annotation -report_unannotated
check_setup -unconstrained_endpoints -loops
report_checks -path_delay max
report_checks -path_delay min
report_check_types -min_pulse_width -min_period -violators
if {[sta::worst_slack -max] < 0 || [sta::worst_slack -min] < 0} {
    error "Timing failed for $::env(SDF)"
}
# A dot in the name of a flattened Verilog cell is a literal character.
write_sdf -divider / $::env(SDF)
write_timing_model $::env(MODEL)
puts "WROTE_TIMING_MODEL $::env(TOP)"
