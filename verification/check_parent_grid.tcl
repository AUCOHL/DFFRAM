# SPDX-License-Identifier: Apache-2.0
# Run in OpenROAD with PDK_ROOT, MACRO_LEF (RAM8) and MACRO_Y (micrometers).
set stdcells $::env(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd
read_lef $stdcells/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $stdcells/lef/sky130_fd_sc_hd.lef
read_lef $::env(MACRO_LEF)
set fp [file tempfile file]
puts $fp {module parent(input clk, input en, input [2:0] a, input [3:0] we, input [31:0] d, output [31:0] q); RAM8 mem(.CLK(clk),.EN0(en),.A0(a),.WE0(we),.Di0(d),.Do0(q)); endmodule}
close $fp
read_verilog $file
file delete $file
link_design parent
initialize_floorplan -site unithd -die_area {0 0 1100 600} -core_area {10 10 1090 590}
make_tracks
set block [ord::get_db_block]
set inst [$block findInst mem]
set dbu [$block getDbUnitsPerMicron]
set ox [expr {100*$dbu}]
set oy [expr {int($::env(MACRO_Y)*$dbu)}]
$inst setLocation $ox $oy
$inst setPlacementStatus LOCKED
add_global_connection -net VPWR -pin_pattern {^VPWR$} -power
add_global_connection -net VGND -pin_pattern {^VGND$} -ground
global_connect
set_voltage_domain -name CORE -power VPWR -ground VGND
define_pdn_grid -name grid -voltage_domains CORE -pins {met5}
add_pdn_stripe -grid grid -layer met4 -width 1.6 -pitch 120 -offset 10
add_pdn_stripe -grid grid -layer met5 -width 1.6 -pitch 153.6 -offset 38.4
add_pdn_connect -grid grid -layers {met4 met5}
define_pdn_grid -name macro -voltage_domains CORE -macro -default -grid_over_pg_pins
add_pdn_connect -grid macro -layers {met4 met5}
pdngen
foreach supply {VPWR VGND} {
    set net [$block findNet $supply]
    set term [$inst findITerm $supply]
    if {[[$term getNet] getName] ne $supply} {error "$supply is unconnected"}
    set pins {}
    foreach pin [[$term getMTerm] getMPins] {
        foreach shape [$pin getGeometry] {
            if {[[$shape getTechLayer] getName] eq "met4"} {
                lappend pins [list [expr {$ox+[$shape xMin]}] [expr {$oy+[$shape yMin]}] [expr {$ox+[$shape xMax]}] [expr {$oy+[$shape yMax]}]]
            }
        }
    }
    set landed 0
    foreach wire [$net getSWires] {
        foreach shape [$wire getWires] {
            if {![$shape isVia]} {continue}
            lassign [$shape getViaXY] x y
            foreach rect $pins {
                lassign $rect xlo ylo xhi yhi
                if {$x >= $xlo && $x <= $xhi && $y >= $ylo && $y <= $yhi} {incr landed; break}
            }
        }
    }
    puts "parent met5 to child $supply at y=$::env(MACRO_Y): $landed via locations"
    if {$landed == 0} {error "No parent met5 connection to child $supply"}
}
