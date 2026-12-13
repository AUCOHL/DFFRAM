# SPDX-License-Identifier: Apache-2.0
# Place the 16 east-side control pins on met3 tracks near their internal sinks.
if {[file normalize $::env(PLACED_DEF)] eq [file normalize RAM1024.def]} {
    error "Choose a separate directory for the candidate DEF"
}
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref sky130_fd_sc_hd]
read_lef $libdir/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $libdir/lef/sky130_fd_sc_hd.lef
read_def $::env(PLACED_DEF)
set block [ord::get_db_block]
set die [$block getDieArea]
set source [open $::env(PLACED_DEF) r]
set pitch 0
while {[gets $source line] >= 0} {
    if {[regexp {^TRACKS Y ([0-9]+) DO ([0-9]+) STEP ([0-9]+) LAYER met3 ;} $line -> offset ntracks pitch]} { break }
    if {[string match {PINS *} $line]} { break }
}
close $source
if {$pitch == 0} {error "Missing horizontal met3 tracks"}
set occupied {}
set changes [open east-pins.csv w]
puts $changes "port,original_y_um,new_y_um,median_receiver_y_um"
foreach term [$block getBTerms] {
    set name [$term getName]
    if {![regexp {^(CLK|EN0|(WE0|A0)\[[0-9]+\])$} $name]} {continue}
    set pins [$term getBPins]
    if {[llength $pins] != 1} {error "Expected one $name port"}
    set pin [lindex $pins 0]
    set boxes [$pin getBoxes]
    if {[llength $boxes] != 1} {error "Expected one rectangle on $name"}
    set box [lindex $boxes 0]
    set layer [$box getTechLayer]
    if {[$layer getName] ne "met3" || [$box xMax] != [$die xMax]} {error "Expected $name on the east met3 boundary"}
    set receivers {}
    foreach iterm [[$term getNet] getITerms] {
        if {[[$iterm getMTerm] getIoType] ne "INPUT"} {continue}
        lassign [$iterm getAvgXY] placed x y
        if {!$placed} {error "Unplaced $name receiver"}
        lappend receivers $y
    }
    if {![llength $receivers]} {error "No placed receiver for $name"}
    set target [lindex [lsort -integer $receivers] [expr {[llength $receivers]/2}]]
    set best {}
    set distance Inf
    for {set i 1} {$i < $ntracks - 1} {incr i} {
        set y [expr {$offset+$i*$pitch}]
        if {abs($y-$target) >= $distance} {continue}
        set free 1
        foreach taken $occupied {
            if {abs($y-$taken) < 3*$pitch} {set free 0; break}
        }
        if {$free} {set best $y; set distance [expr {abs($y-$target)}]}
    }
    if {$best eq {}} {error "No available track for $name"}
    lappend occupied $best
    set old [expr {([$box yMin]+[$box yMax])/2}]
    set delta [expr {$best-$old}]
    odb::dbBox_create $pin $layer [$box xMin] [expr {[$box yMin]+$delta}] [$box xMax] [expr {[$box yMax]+$delta}]
    odb::dbBox_destroy $box
    puts $changes [join [list $name [ord::dbu_to_microns $old] [ord::dbu_to_microns $best] [ord::dbu_to_microns $target]] ,]
}
close $changes
if {[llength $occupied] != 16} {error "Expected 16 single-port controls"}
check_placement -verbose
write_def RAM1024.def
