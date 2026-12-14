# SPDX-License-Identifier: Apache-2.0
# Check the one reused diode and two new diodes in each SKY130 HD test fixture.
read_db $::env(INPUT_ODB)
check_placement -verbose
set inputs [open $::env(RECEIVER_MAP) r]
gets $inputs
set reused {DIODE_A1[0].__cell__}
if {[info exists ::env(REUSED_DIODE)]} {set reused $::env(REUSED_DIODE)}
set expected [list $reused DFFRAM_ANTENNA_1 DFFRAM_ANTENNA_2]
set block [ord::get_db_block]
set instances [dict create]
foreach inst [$block getInsts] {
    dict set instances [string map [list "\\" ""] [$inst getName]] $inst
}
foreach diode_name $expected {
    if {[gets $inputs line] < 0} {error "Missing receiver for $diode_name"}
    lassign [split $line ,] net pin
    lassign [split $pin /] cell terminal
    set diode [dict get $instances $diode_name]
    set receiver [dict get $instances $cell]
    set signal [[$diode findITerm DIODE] getNet]
    if {$signal eq "NULL" || $signal ne [[$receiver findITerm $terminal] getNet]
        || [string map [list "\\" ""] [$signal getName]] ne $net} {
        error "$diode_name does not protect $pin on $net"
    }
    foreach {port supply} {VPWR VPWR VPB VPWR VGND VGND VNB VGND} {
        if {[[$diode findITerm $port] getNet] ne [$block findNet $supply]} {
            error "$diode_name/$port is not connected to $supply"
        }
    }
    set d [$diode getBBox]
    set g [$receiver getBBox]
    if {[$d yMin] != [$g yMin] || ([$d xMax] != [$g xMin] && [$d xMin] != [$g xMax])} {
        error "$diode_name does not abut $pin"
    }
}
if {[gets $inputs line] >= 0} {error "Unexpected receiver $line"}
close $inputs
puts "Verified receiver abutment, signals and supplies for one reused diode and two added diodes."
