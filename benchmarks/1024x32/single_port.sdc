# SPDX-License-Identifier: Apache-2.0
# Common SKY130 parent constraints for the native single-port 4 KiB macros.
set period 16.5
if {[info exists ::env(PERIOD_NS)]} { set period $::env(PERIOD_NS) }
if {[llength [get_ports -quiet CLK]]} {
    set clock_port [get_ports CLK]
    set inputs [get_ports {A0* Di0* WE0* EN0}]
    set outputs [get_ports Do0*]
} elseif {[llength [get_ports -quiet clk0]]} {
    set clock_port [get_ports clk0]
    set inputs [get_ports {addr0* din0* wmask0* web0 csb0}]
    set outputs [get_ports dout0*]
} else {
    set clock_port [get_ports clk]
    set inputs [get_ports {addr_rw* D* we*}]
    set outputs [get_ports Q*]
}
create_clock -name memory -period $period $clock_port
set_clock_transition 0.15 [get_clocks memory]
set_clock_uncertainty 0.25 [get_clocks memory]
set_propagated_clock [get_clocks memory]
set_input_delay 3.3 -clock memory $inputs
set_output_delay 3.3 -clock memory $outputs
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin Y $inputs
set_load 0.0334 $outputs
