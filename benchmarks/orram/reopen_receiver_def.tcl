# SPDX-License-Identifier: Apache-2.0
# Run from the candidate directory containing ram.def. SDC is the producer's SDC.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty $libdir/lib/${scl}__tt_025C_1v80.lib
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef
read_def ram.def
write_db ram.odb
write_verilog ram.v
write_abstract_lef ram.lef
if {[file normalize $::env(SDC)] ne [file normalize ram.sdc]} {
    file copy -force $::env(SDC) ram.sdc
}
