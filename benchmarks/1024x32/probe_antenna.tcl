# SPDX-License-Identifier: Apache-2.0
# Evaluate two otherwise identical post-PDN placements before detailed routing.
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref sky130_fd_sc_hd]
read_liberty $libdir/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_lef $libdir/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $libdir/lef/sky130_fd_sc_hd.lef
read_def $::env(PLACED_DEF)
read_sdc $::env(SDC)
check_placement -verbose
set_routing_layers -signal met1-met5 -clock met1-met5
global_route -congestion_iterations 50 -verbose -allow_congestion
check_antennas -report_file antenna.rpt
