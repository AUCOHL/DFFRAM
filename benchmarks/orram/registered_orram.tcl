# SPDX-License-Identifier: Apache-2.0
# Physically register and enable the native 32-bit ORRAM read ports.
# Run in an output directory with WORDS and PDK_ROOT set. The placement,
# PDN, I/O, filler and router for the array use the native OpenROAD RAM APIs.
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty $libdir/lib/${scl}__tt_025C_1v80.lib
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef
generate_ram_netlist -word_size 32 -num_words $::env(WORDS) -rw_ports 1 -r_ports 1 \
    -mask_size 8 -column_mux_ratio 1 -use_latch 1 -storage_cell ${scl}__dlxtp_1 -tapcell ${scl}__tapvpwrvgnd_1 -max_tap_dist 15
ord::design_created
set block [ord::get_db_block]
set db [ord::get_db]
set die [$block getDieArea]
set row [lindex [$block getRows] 0]
foreach other [$block getRows] {
    if {[lindex [$other getOrigin] 1] > [lindex [$row getOrigin] 1]} { set row $other }
}
set site [$row getSite]
set sw [$site getWidth]
set rh [$site getHeight]
set count [$row getSiteCount]
lassign [$row getOrigin] x0 last_y
set top_y [expr {$last_y + $rh}]
set first_orient [expr {[$row getOrient] eq "R0" ? "MX" : "R0"}]
$block setDieArea [odb::new_Rect [$die xMin] [$die yMin] [$die xMax] [expr {[$die yMax]+4*$rh}]]
for {set r 0} {$r < 4} {incr r} {
    set ori [expr {$r % 2 ? [$row getOrient] : $first_orient}]
    set y [expr {$top_y + $r*$rh}]
    set rows($r) [odb::dbRow_create $block sync_row_$r $site $x0 $y $ori HORIZONTAL $count $sw]
}
proc new_cell {name type connections} {
    global block db scl
    set cell [odb::dbInst_create $block [$db findMaster ${scl}__$type] $name]
    foreach {pin net} $connections { [$cell findITerm $pin] connect $net }
    return $cell
}
proc place_at {cell row slot} {
    global rows x0 top_y rh sw
    $cell setOrient [$rows($row) getOrient]
    $cell setLocation [expr {$x0+$slot*$sw}] [expr {$top_y+$row*$rh}]
    $cell setPlacementStatus PLACED
    return [expr {[[$cell getMaster] getWidth]/$sw}]
}
proc port {name} { global block; return [[$block findBTerm $name] getNet] }
proc internal {name} { global block; return [odb::dbNet_create $block $name] }
proc split_core {name internal_name} {
    set core [internal $internal_name]
    # Keep the public pad on its original net and move the native array onto the new wire.
    foreach term [[port $name] getITerms] { $term connect $core }
    return $core
}
# Split the native bus from the pad, mask its read on enable and capture it.
# Four extra site rows put the even and odd output bits of each port in
# separate rows and leave room between them for clock and write-mask buffers.
for {set p 0} {$p < 2} {incr p} {
    set enable [internal EN$p]
    set pad [odb::dbBTerm_create $enable EN$p]
    $pad setIoType INPUT
    set buffered [internal sync_en_$p]
    lappend cells([expr {2*$p}],1) [new_cell sync_enbuf_$p buf_8 [list A $enable X $buffered]]
    for {set half 0} {$half < 2} {incr half} {
        set clock($p,$half) [internal sync_clk_${p}_$half]
        set spare_slot [expr {$half*16 + 3}]
        lappend cells([expr {2*$p}],$spare_slot) [new_cell sync_clkbuf_${p}_$half clkbuf_8 [list A [port clk] X $clock($p,$half)]]
    }
    for {set b 0} {$b < 32} {incr b} {
        set out [format {Q%d[%d]} $p $b]
        set raw [split_core $out sync_read_${p}_$b]
        set data [internal sync_d_${p}_$b]
        set lane [expr {2*$p+$b%2}]
        lappend cells($lane,$b) [new_cell sync_mask_${p}_$b and2_1 [list A $raw B $buffered X $data]]
        lappend cells($lane,$b) [new_cell sync_ff_${p}_$b dfxtp_1 [list D $data CLK $clock($p,[expr {$b/16}]) Q [port $out]]]
    }
}
for {set b 0} {$b < 4} {incr b} {
    set mask [format {we[%d]} $b]
    set core [split_core $mask sync_we_$b]
    lappend cells(0,[expr {2*$b+9}]) [new_cell sync_wemask_$b and2_1 [list A [port $mask] B [port EN0] X $core]]
}
# Each slot has a well tap at its left edge and a second in the remaining space.
for {set r 0} {$r < 4} {incr r} {
    for {set b 0} {$b < 32} {incr b} {
        set start [expr {$b*$count/32}]
        set end [expr {($b+1)*$count/32}]
        set x $start
        incr x [place_at [new_cell sync_tap_${r}_${b}_a tapvpwrvgnd_1 {}] $r $x]
        if {[info exists cells($r,$b)]} {
            foreach cell $cells($r,$b) { incr x [place_at $cell $r $x] }
        }
        set x [expr {max($x,($start+$end)/2)}]
        incr x [place_at [new_cell sync_tap_${r}_${b}_b tapvpwrvgnd_1 {}] $r $x]
        if {$x > $end} { error "Interface cells exceed their slot at row $r, bit $b" }
    }
}
check_placement -verbose
ram::ram_pdngen VDD VSS met1 [ord::microns_to_dbu 0.48] met2 [ord::microns_to_dbu 0.48] [ord::microns_to_dbu 40] met3 [ord::microns_to_dbu 0.48] [ord::microns_to_dbu 20]
make_tracks -x_offset 0 -y_offset 0
ram::ram_pinplacer met2 met3
ram::ram_filler [list ${scl}__fill_1 ${scl}__fill_2 ${scl}__fill_4 ${scl}__fill_8]
write_verilog placed.v
ram::ram_routing
set violations [drt::detailed_route_num_drvs]
set connected [design_is_routed]
puts "ROUTING_VIOLATIONS $violations"
puts "DESIGN_IS_ROUTED $connected"
write_def ram.def
write_db ram.odb
write_verilog ram.v
if {!$connected || $violations != 0} { error "Detailed routing did not close" }
write_abstract_lef ram.lef
