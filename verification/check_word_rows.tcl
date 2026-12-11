# SPDX-License-Identifier: Apache-2.0
# Check a word-row placement against the requested word count and data width.
read_db $::env(INPUT_ODB)
check_placement -verbose
set row_by_word [dict create]
set bits_by_word [dict create]
foreach inst [[ord::get_db_block] getInsts] {
    set name [string map [list "\\" ""] [$inst getName]]
    if {![regexp {^(.*\mWORD\[[0-9]+\]\.W)\..*\.STORAGE$} $name -> word]} { continue }
    set y [[$inst getBBox] yMin]
    if {[dict exists $row_by_word $word] && [dict get $row_by_word $word] != $y} {
        error "Storage cells in $word span multiple rows"
    }
    dict set row_by_word $word $y
    dict incr bits_by_word $word
}
set expected $::env(WORDS)
set ys [lsort -integer -unique [dict values $row_by_word]]
if {[dict size $row_by_word] != $expected || [llength $ys] != $expected} {
    error "Expected one distinct storage row per word in a $expected-word RAM"
}
set row [lindex [[ord::get_db_block] getRows] 0]
set pitch [[$row getSite] getHeight]
if {[lindex $ys end] - [lindex $ys 0] != ($expected - 1) * $pitch} {
    error "Expected consecutive word rows at the $pitch DBU site pitch"
}
dict for {word bits} $bits_by_word {
    if {$bits != $::env(BITS)} { error "$word has $bits storage bits, expected $::env(BITS)" }
}
puts "Verified $expected word rows with $::env(BITS) storage bits per row."
