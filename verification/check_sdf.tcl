# SPDX-License-Identifier: Apache-2.0
# Run in standalone OpenSTA with TOP, NETLIST, LIBERTY and SDF for one corner.
read_liberty $::env(LIBERTY)
read_verilog $::env(NETLIST)
link_design $::env(TOP)
read_sdf $::env(SDF)

set scratch [file tempfile report_path]
close $scratch
try {
    foreach {kind command} {
        cell_delay {report_annotated_delay -cell}
        interconnect {report_annotated_delay -net -from_in_ports -to_out_ports}
        timing_check {report_annotated_check}
    } {
        {*}$command > $report_path
        set stream [open $report_path r]
        set report [read $stream]
        close $stream
        puts $report
        if {![regexp -line {^[ \t]*([0-9]+)[ \t]+([0-9]+)[ \t]+([0-9]+)[ \t]*$} $report -> total annotated missing]} {
            error "Missing $kind annotation counts for $::env(SDF)"
        }
        # OpenSTA can omit tristate enable/disable cell delays from its SDF.
        if {$annotated == 0 || ($kind ne "cell_delay" && $missing != 0)} {
            error "Incomplete $kind annotation for $::env(SDF): $annotated of $total"
        }
        puts "SDF_COVERAGE $kind $annotated $total"
    }
} finally {
    file delete $report_path
}
