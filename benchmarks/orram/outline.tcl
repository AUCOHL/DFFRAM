# SPDX-License-Identifier: Apache-2.0
# Run in OpenROAD with PDK_ROOT, WORDS, USE_LATCH and COLUMN_MUX set.
# BITS defaults to the 64-bit width in the paper.
# Set ROUTED_LEF to a filename to run the native router and export an abstract.
# Set BEHAVIORAL_VERILOG to export the behavioral model of the same configuration.
# READ_PORTS adds dedicated read ports alongside the read/write port.
# PLACED_NETLIST exports the generated gates when routing is disabled.
# ROUTED_PREFIX exports the routed DEF, OpenDB and gate netlist for extraction.
# Set CELL_AREAS to export instance counts and summed physical area by master.
# Set PIN_SPANS with ROUTED_LEF to measure the spans of placed signal pins.
# ORRAM_CELLS can specify the native list of role/master pairs.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty $libdir/lib/${scl}__tt_025C_1v80.lib
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef

set bits 64
if {[info exists ::env(BITS)]} { set bits $::env(BITS) }
set options [list -word_size $bits -num_words $::env(WORDS) -rw_ports 1 -mask_size 8 \
    -column_mux_ratio $::env(COLUMN_MUX) -use_latch $::env(USE_LATCH) \
    -tapcell ${scl}__tapvpwrvgnd_1 -max_tap_dist 15]
if {[info exists ::env(READ_PORTS)]} {
    lappend options -r_ports $::env(READ_PORTS)
}
if {[info exists ::env(ORRAM_STORAGE)]} {
    lappend options -storage_cell $::env(ORRAM_STORAGE)
}
if {[info exists ::env(BEHAVIORAL_VERILOG)]} {
    lappend options -write_behavioral_verilog $::env(BEHAVIORAL_VERILOG)
}
if {[info exists ::env(ORRAM_CELLS)]} {
    lappend options -cells $::env(ORRAM_CELLS)
}
if {[info exists ::env(ROUTED_LEF)]} {
    generate_ram {*}$options -routing_layer {met1 0.48} -ver_layer {met2 0.48 40} \
        -hor_layer {met3 0.48 20} -filler_cells [list ${scl}__fill_1 ${scl}__fill_2 ${scl}__fill_4 ${scl}__fill_8]
    write_abstract_lef $::env(ROUTED_LEF)
    if {[info exists ::env(ROUTED_PREFIX)]} {
        write_def $::env(ROUTED_PREFIX).def
        write_db $::env(ROUTED_PREFIX).odb
        write_verilog $::env(ROUTED_PREFIX).v
        set violations [drt::detailed_route_num_drvs]
        puts "ROUTING_VIOLATIONS $violations"
        if {$violations != 0} { error "ORRAM detailed routing has $violations violations" }
    }
    if {[llength [info commands design_is_routed]]} {
        set connected [design_is_routed]
        puts "DESIGN_IS_ROUTED $connected"
        if {!$connected} { error "ORRAM detailed routing has disconnected nets" }
    }
} else {
    generate_ram_netlist {*}$options
    if {[info exists ::env(PLACED_NETLIST)]} {
        ord::design_created
        write_verilog $::env(PLACED_NETLIST)
    }
}
if {[info exists ::env(CELL_AREAS)]} {
    source [file join [file dirname [info script]] cell_areas.tcl]
}
if {[info exists ::env(PIN_SPANS)]} {
    source [file join [file dirname [info script]] pin_spans.tcl]
}

set box [[ord::get_db_block] getDieArea]
set w [ord::dbu_to_microns [$box dx]]
set h [ord::dbu_to_microns [$box dy]]
puts [format "OUTLINE words=%d bits=%d latch=%d mux=%d width_um=%.2f height_um=%.2f bits_mm2=%.2f" \
    $::env(WORDS) $bits $::env(USE_LATCH) $::env(COLUMN_MUX) $w $h [expr {$::env(WORDS)*$bits*1e6/($w*$h)}]]
