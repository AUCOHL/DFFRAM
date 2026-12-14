# SPDX-License-Identifier: Apache-2.0
# Run once per process/RC corner on the gate netlist and its extracted SPEF.
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref sky130_fd_sc_hd]
if {[info exists ::env(BENCH_CELL_LIB_DIR)]} { set libdir $::env(BENCH_CELL_LIB_DIR) }
set scl [file tail $libdir]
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
puts [format "ELECTRICAL slew=%d capacitance=%d fanout=%d" \
    [sta::max_slew_violation_count] [sta::max_capacitance_violation_count] [sta::max_fanout_violation_count]]
if {[info exists ::env(SWEEP_SETUP_PERIOD)]} {
    source [file join [file dirname [info script]] setup_period.tcl]
}
if {[info exists ::env(ACTIVITY_VCD)]} {
    set scope dual_port_activity/dut
    if {[info exists ::env(ACTIVITY_SCOPE)]} { set scope $::env(ACTIVITY_SCOPE) }
    read_vcd -scope $scope $::env(ACTIVITY_VCD)
    report_activity_annotation
    if {[info exists ::env(TRISTATE_ACTIVITY)]} {
        puts "POWER_WITH_RESOLVED_ACTIVITY_ON_EVERY_DRIVER"
        report_power -digits 6
        set table [open $::env(TRISTATE_ACTIVITY) r]
        set drivers [dict create]
        while {[gets $table line] >= 0} {
            lassign [split $line "\t"] name activity duty
            dict set drivers $name [list $activity $duty]
        }
        close $table
        set clocks [all_clocks]
        if {[llength $clocks] != 1} { error "Expected one clock for the activity workload" }
        set clock_name [get_full_name [lindex $clocks 0]]
        set count 0
        foreach cell [get_cells -hierarchical *] {
            set name [string map [list "\\" ""] [get_full_name $cell]]
            if {![dict exists $drivers $name]} { continue }
            lassign [dict get $drivers $name] activity duty
            set output [get_pins -of_objects $cell -filter {name == Z}]
            if {[llength $output] != 1} { error "Expected a single tristate output on $name" }
            set_power_activity -pins $output -activity $activity -duty $duty -clock $clock_name
            incr count
        }
        if {$count != [dict size $drivers]} { error "Missing tristate activity assignments" }
        puts "POWER_WITH_SELECTED_DRIVER_ACTIVITY $count"
    }
    report_power -digits 6
}
