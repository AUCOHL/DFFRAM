# SPDX-License-Identifier: Apache-2.0
# Route a DFFRAM post-PDN DEF with the OpenROAD build used to generate ORRAM.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty $libdir/lib/${scl}__tt_025C_1v80.lib
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef
read_def $::env(PLACED_DEF)
read_sdc $::env(SDC)
if {[info exists ::env(ROUTE_MAX_LAYER)]} {
    set top $::env(ROUTE_MAX_LAYER)
    set_routing_layers -signal met1-$top -clock met1-$top
}
check_placement -verbose
global_route -congestion_iterations 50 -verbose
write_guides route.guide
detailed_route -output_drc route.drc
set connected [design_is_routed]
set violations [drt::detailed_route_num_drvs]
puts "DESIGN_IS_ROUTED $connected"
puts "ROUTING_VIOLATIONS $violations"
write_db ram.odb
write_def ram.def
write_verilog ram.v
if {!$connected || $violations != 0} { error "Detailed routing did not close" }
write_abstract_lef ram.lef
file copy -force $::env(SDC) ram.sdc
