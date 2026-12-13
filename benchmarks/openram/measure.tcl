# SPDX-License-Identifier: Apache-2.0
# Run in the simulation output directory with OpenSTA.
set macro $::env(TOP)
set aw [expr {int(ceil(log($::env(WORDS))/log(2))) - 1}]
set scl sky130_fd_sc_hd
read_liberty [file join $::env(PDK_ROOT) sky130A libs.ref $scl lib ${scl}__tt_025C_1v80.lib]
read_liberty $::env(MACRO_LIB)

# Keep the SRAM as a Liberty leaf. The parent port names match the VCD.
set f [open measure_wrapper.v w]
puts $f [format {module measure_wrapper(input clk0, clk1, csb0, csb1, web0,
    input [3:0] wmask0, input [%d:0] addr0, addr1, input [31:0] din0,
    output [31:0] dout0, dout1);
    %s dut(.clk0(clk0), .clk1(clk1), .csb0(csb0), .csb1(csb1), .web0(web0),
        .wmask0(wmask0), .addr0(addr0), .addr1(addr1), .din0(din0),
        .dout0(dout0), .dout1(dout1));
endmodule} $aw $macro]
close $f
read_verilog measure_wrapper.v
link_design measure_wrapper

set bench [file join [file dirname [info script]] .. orram]
set ::env(SDC) [file join $bench dual_port.sdc]
read_sdc $::env(SDC)

read_vcd -scope dual_port_activity/dut activity.vcd
report_activity_annotation
report_power -digits 6
report_checks -path_delay max
report_check_types -min_period
source [file join $bench setup_period.tcl]
