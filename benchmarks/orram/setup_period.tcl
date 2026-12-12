# SPDX-License-Identifier: Apache-2.0
# Source in a freshly timed dual-port design. Keep both external delays fixed
# while changing the period so half-cycle paths and latch borrowing are retimed.
proc slack_at_period {ns} {
    set ::env(PERIOD_NS) $ns
    read_sdc $::env(SDC)
    return [sta::worst_slack -max]
}
set original 16.5
if {[info exists ::env(PERIOD_NS)]} { set original $::env(PERIOD_NS) }
set original_slack [sta::worst_slack -max]
set lo 1.0
set hi 128.0
if {[slack_at_period $lo] >= 0 || [slack_at_period $hi] < 0} {
    error "Setup period lies outside the 1 to 128 ns search interval"
}
while {$hi - $lo > 0.01} {
    set mid [expr {($lo + $hi) / 2.0}]
    if {[slack_at_period $mid] < 0} { set lo $mid } else { set hi $mid }
}
set setup [slack_at_period $hi]
puts [format "SETUP_PERIOD ns=%.5f setup_ns=%.6f hold_ns=%.6f" $hi $setup [sta::worst_slack -min]]
if {abs([slack_at_period $original] - $original_slack) > 0.0001} {
    error "Clock sweep failed to reproduce the original setup slack"
}
