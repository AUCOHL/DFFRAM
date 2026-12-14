# SPDX-License-Identifier: Apache-2.0
# With no report, select every bank input. EXPAND_BANK_CONTROLS selects repeated
# read/clock/enable inputs and can be combined with the reported receivers.
# OpenSTA's Tcl source command records the current file in sta::sdc_file.
set script [expr {[info script] eq {} ? $::sta::sdc_file : [info script]}]
source [file join [file dirname $script] .. .. librelane_plugin_dffram scripts receiver_inputs.tcl]
read_db $::env(INPUT_ODB)
set selective [info exists ::env(ANTENNA_REPORT)]
set expand [expr {[info exists ::env(EXPAND_BANK_CONTROLS)] && $::env(EXPAND_BANK_CONTROLS)}]
if {[info exists ::env(ANTENNA_MULTIPLE)] && !$selective} {
    error "ANTENNA_MULTIPLE requires an antenna report"
}
set targets {}
if {$selective} {
    set multiple [expr {[info exists ::env(ANTENNA_MULTIPLE)] ? $::env(ANTENNA_MULTIPLE) : 1.0}]
    set targets [dict get [dffram::antenna_targets $::env(ANTENNA_REPORT) $multiple] targets]
}
dffram::receiver_map [ord::get_db_block] $::env(OUTPUT_MAP) $targets $selective $expand
