# SPDX-License-Identifier: Apache-2.0
source [file join $::env(SCRIPTS_DIR) openroad common io.tcl]
set script [expr {[info script] eq {} ? $::sta::sdc_file : [info script]}]
source [file join [file dirname $script] receiver_inputs.tcl]
read_current_odb
set report [file join $::env(STEP_DIR) antenna.rpt]
check_antennas -report_file $report
set result [dffram::antenna_targets $report $::env(DFFRAM_ANTENNA_MULTIPLE)]
set count [dffram::receiver_map [ord::get_db_block] [file join $::env(STEP_DIR) receivers.csv] \
    [dict get $result targets] 1 0 [file join $::env(STEP_DIR) other-terminals.csv]]
foreach metric {nominal_nets nominal_pins above_nets above_pins} {
    utl::metric_integer dffram__antenna__${metric} [dict get $result $metric]
}
utl::metric_integer dffram__antenna__placeable_pins $count
utl::metric_float dffram__antenna__peak_failing_multiple [dict get $result peak]
if {[info exists ::env(DFFRAM_PROPOSE_JUMPERS)] && $::env(DFFRAM_PROPOSE_JUMPERS)} {
    # The proposal and its antenna report must describe the same detailed wires.
    write_def [file join $::env(STEP_DIR) ram.def]
}
