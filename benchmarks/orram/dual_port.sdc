# SPDX-License-Identifier: Apache-2.0
# Common parent timing constraints for 32-bit 1RW1R macros.
set period 16.5
if {[info exists ::env(PERIOD_NS)]} { set period $::env(PERIOD_NS) }
if {[llength [get_ports -quiet CLK]]} {
    set clock_port [get_ports CLK]
    set inputs [get_ports {A0* A1* Di0* WE0* EN*}]
    set outputs [get_ports {Do0* Do1*}]
} elseif {[llength [get_ports -quiet clk0]]} {
    set clock_port [get_ports {clk0 clk1}]
    set inputs [get_ports {csb* web0 wmask0* addr* din0*}]
    set outputs [get_ports {dout0* dout1*}]
} else {
    set clock_port [get_ports clk]
    set inputs [get_ports -quiet {addr_* D* we* EN*}]
    set outputs [get_ports {Q0* Q1*}]
}
create_clock -name memory -period $period $clock_port
set_clock_transition 0.15 [get_clocks memory]
set_clock_uncertainty 0.25 [get_clocks memory]
set_propagated_clock [get_clocks memory]
set_input_delay 3.3 -clock memory $inputs
set_output_delay 3.3 -clock memory $outputs
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin Y $inputs
set_load 0.0334 $outputs
