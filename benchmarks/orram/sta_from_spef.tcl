# SPDX-License-Identifier: Apache-2.0
# Run once per process/RC corner on the gate netlist and its extracted SPEF.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_lef [file join $libdir techlef ${scl}__nom.tlef]
read_lef [file join $libdir lef ${scl}.lef]
read_liberty [file join $libdir lib ${scl}__$::env(PVT).lib]
read_verilog $::env(NETLIST)
link_design $::env(TOP)
read_sdc $::env(SDC)
read_spef $::env(SPEF)
report_parasitic_annotation -report_unannotated
check_setup -unconstrained_endpoints -loops
report_checks -path_delay max -group_path_count 1
report_checks -path_delay min -group_path_count 1
puts [format "SLACK setup_ns=%.6f hold_ns=%.6f" [sta::worst_slack -max] [sta::worst_slack -min]]
if {[info exists ::env(ACTIVITY_VCD)]} {
    read_vcd -scope dual_port_activity/dut $::env(ACTIVITY_VCD)
    report_activity_annotation
    report_power -digits 6
}
