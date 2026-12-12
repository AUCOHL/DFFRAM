# SPDX-License-Identifier: Apache-2.0
# Check a word-row placement against the requested word count and data width.
# Use the post-PDN ODB so signal and supply terminals have pin shapes.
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
set words_per_row 1
if {[info exists ::env(WORDS_PER_ROW)]} { set words_per_row $::env(WORDS_PER_ROW) }
set rows [expr {$expected / $words_per_row}]
set ys [lsort -integer -unique [dict values $row_by_word]]
if {[dict size $row_by_word] != $expected || [llength $ys] != $rows} {
    error "Expected $expected words on $rows distinct storage rows"
}
if {$words_per_row == 2} {
    set ordered [lsort -dictionary [dict keys $row_by_word]]
    foreach a [lrange $ordered 0 [expr {$rows - 1}]] b [lreverse [lrange $ordered $rows end]] {
        if {[dict get $row_by_word $a] != [dict get $row_by_word $b]} {
            error "Expected $a and $b to share a physical row"
        }
    }
}
set row [lindex [[ord::get_db_block] getRows] 0]
set pitch [[$row getSite] getHeight]
for {set i 0} {$i < $rows} {incr i} {
    set offset $i
    if {[info exists ::env(COLUMN_LAYOUT)] && $::env(COLUMN_LAYOUT)} {
        set offset [expr {9 * ($i / 8) + ($i % 8) + ($i % 8 >= 4)}]
    }
    if {[lindex $ys $i] - [lindex $ys 0] != $offset * $pitch} {
        error "Unexpected position of storage row $i at site pitch $pitch"
    }
}
dict for {word bits} $bits_by_word {
    if {$bits != $::env(BITS)} { error "$word has $bits storage bits, expected $::env(BITS)" }
}
puts "Verified $rows rows with $words_per_row word(s) per row and $::env(BITS) bits per word."
