# SPDX-License-Identifier: Apache-2.0
set corner nom_typ_1p20V_25C
foreach {variant master} {1rw RAM256 1rw1r RAM256_1RW1R} {
    read_liberty [file join $::env(DFFRAM_VIEWS) ihp-sg13g2-256x32-$variant lib $corner ${master}__${corner}.lib]
}
foreach ports {1P 2P} {
    read_liberty [file join $::env(IHP_SRAM) lib RM_IHPSG13_${ports}_256x32_c2_bm_bist_typ_1p20V_25C.lib]
}
read_verilog [file join [file dirname [info script]] read_delay_256.v]
link_design read_delay_256
create_clock -name clk -period 16.5 [get_ports clk]
set_clock_transition 0.040 [get_clocks clk]
set_load 0.010 [all_outputs]
set_output_delay 0 -clock clk [all_outputs]

foreach bus {dff_1rw dff_1rw1r_a dff_1rw1r_b ihp_1p ihp_2p_a ihp_2p_b} {
    set outputs [get_ports [format {%s[*]} $bus]]
    if {[llength $outputs] != 32} { error "Expected 32 outputs on $bus" }
    puts "\n$bus"
    report_checks -from [get_clocks clk] -to $outputs -path_delay max -digits 4
}
