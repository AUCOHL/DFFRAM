# SPDX-License-Identifier: Apache-2.0
# Source after cell and IO placement. Set PIN_SPANS to the output TSV path.
set report [open $::env(PIN_SPANS) w]
puts $report "net\tpins\twidth_um\theight_um"
foreach net [[ord::get_db_block] getNets] {
    if {[$net getSigType] in {POWER GROUND}} { continue }
    set min_x Inf
    set min_y Inf
    set max_x -Inf
    set max_y -Inf
    set n 0
    foreach {terms method} [list [$net getITerms] getAvgXY [$net getBTerms] getFirstPinLocation] {
        foreach term $terms {
            lassign [$term $method] placed x y
            if {!$placed} { error "Missing pin location on [$net getName]" }
            set min_x [expr {min($min_x, $x)}]
            set min_y [expr {min($min_y, $y)}]
            set max_x [expr {max($max_x, $x)}]
            set max_y [expr {max($max_y, $y)}]
            incr n
        }
    }
    if {$n >= 2} {
        set width [ord::dbu_to_microns [expr {int($max_x - $min_x)}]]
        set height [ord::dbu_to_microns [expr {int($max_y - $min_y)}]]
        puts $report [join [list [$net getName] $n $width $height] "\t"]
    }
}
close $report
