# SPDX-License-Identifier: Apache-2.0
# Run in an empty directory with OpenROAD 93e80ffb10. Both designs use the same
# global route, wire RC layers, timing constraints and SPEF export.
set bench [file dirname [file normalize [info script]]]
if {![info exists ::env(SDC)]} {set ::env(SDC) [file join $bench single_port.sdc]}

proc measure_global {} {
    set block [ord::get_db_block]
    if {[$block getName] ne $::env(TOP)} {error "Unexpected top for the timing benchmark"}
    set tech [[ord::get_db] getTech]
    puts "ROUTE_UNITS def=[$block getDefUnits] dbu=[$tech getDbUnitsPerMicron]"
    set placement_ok [expr {![catch {check_placement -verbose} placement_error]}]
    puts "PLACEMENT_CHECK_PASSED $placement_ok $placement_error"
    read_sdc $::env(SDC)
    set_wire_rc -signal -layer met2
    set_wire_rc -clock -layer met4
    set_routing_layers -signal met1-met5 -clock met1-met5
    global_route -congestion_iterations 50 -verbose -allow_congestion
    estimate_parasitics -global_routing -spef_file global.spef
    write_verilog ram.v
}

switch -- $::env(TOP) {
    RAM1024 {
        set libdir [file join $::env(PDK_ROOT) sky130A libs.ref sky130_fd_sc_hd]
        read_liberty $libdir/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
        read_lef $libdir/techlef/sky130_fd_sc_hd__nom.tlef
        read_lef $libdir/lef/sky130_fd_sc_hd.lef
        read_def $::env(PLACED_DEF)
        measure_global
    }
    RAM1024x32 {
        # Stop the native generator after PDN, fillers and pin placement. Its
        # normal routing command invokes both global and detailed routing.
        set ::env(WORDS) 1024
        set ::env(BITS) 32
        set ::env(READ_PORTS) 0
        set ::env(COLUMN_MUX) 4
        set ::env(USE_LATCH) 1
        set ::env(ORRAM_STORAGE) sky130_fd_sc_hd__dlxtp_1
        set ::env(ROUTED_LEF) unused.lef
        rename ::ram::ram_routing ::ram::native_routing
        proc ::ram::ram_routing {} {measure_global; exit 0}
        source [file join $bench .. orram outline.tcl]
    }
    default {error "Expected TOP=RAM1024 or RAM1024x32"}
}
