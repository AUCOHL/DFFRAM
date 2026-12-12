# SPDX-License-Identifier: Apache-2.0
# Source after loading a placed database. Set CELL_AREAS to the output CSV.
set block [ord::get_db_block]
set counts [dict create]
set areas [dict create]
foreach inst [$block getInsts] {
    set master [$inst getMaster]
    set name [$master getName]
    if {![dict exists $counts $name]} {
        set width [ord::dbu_to_microns [$master getWidth]]
        set height [ord::dbu_to_microns [$master getHeight]]
        dict set areas $name [expr {$width * $height}]
    }
    dict incr counts $name
}
set report [open $::env(CELL_AREAS) w]
puts $report "master,count,area_um2"
foreach name [lsort [dict keys $counts]] {
    set n [dict get $counts $name]
    puts $report [format "%s,%d,%.4f" $name $n [expr {$n * [dict get $areas $name]}]]
}
close $report
