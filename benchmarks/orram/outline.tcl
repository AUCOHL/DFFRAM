# SPDX-License-Identifier: Apache-2.0
# Run in OpenROAD with PDK_ROOT, WORDS, USE_LATCH and COLUMN_MUX set.
# Set ROUTED_LEF to a filename to run the native router and export an abstract.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty $libdir/lib/${scl}__tt_025C_1v80.lib
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef

set options [list -word_size 64 -num_words $::env(WORDS) -rw_ports 1 -mask_size 8 \
    -column_mux_ratio $::env(COLUMN_MUX) -use_latch $::env(USE_LATCH) \
    -tapcell ${scl}__tapvpwrvgnd_1 -max_tap_dist 15]
if {[info exists ::env(ROUTED_LEF)]} {
    generate_ram {*}$options -routing_layer {met1 0.48} -ver_layer {met2 0.48 40} \
        -hor_layer {met3 0.48 20} -filler_cells [list ${scl}__fill_1 ${scl}__fill_2 ${scl}__fill_4 ${scl}__fill_8]
    write_abstract_lef $::env(ROUTED_LEF)
} else {
    generate_ram_netlist {*}$options
}

set box [[ord::get_db_block] getDieArea]
set w [ord::dbu_to_microns [$box dx]]
set h [ord::dbu_to_microns [$box dy]]
puts [format "OUTLINE words=%d bits=64 latch=%d mux=%d width_um=%.2f height_um=%.2f bits_mm2=%.2f" \
    $::env(WORDS) $::env(USE_LATCH) $::env(COLUMN_MUX) $w $h [expr {$::env(WORDS)*64e6/($w*$h)}]]
