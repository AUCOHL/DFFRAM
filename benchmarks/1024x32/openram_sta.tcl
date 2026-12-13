# SPDX-License-Identifier: Apache-2.0
# Run in the OpenRAM workload directory with MACRO_LIB, PDK_ROOT and ACTIVITY_VCD set.
set bench [file dirname [file normalize [info script]]]
set scl sky130_fd_sc_hd
set ref [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_liberty [file join $ref lib ${scl}__tt_025C_1v80.lib]
read_liberty $::env(MACRO_LIB)

set file [open measure_wrapper.v w]
puts $file {module measure_wrapper(input clk0, csb0, web0, input [3:0] wmask0,
    input [9:0] addr0, input [31:0] din0, output [31:0] dout0);
    wire spare_dout;
    sky130_sram_1rw_32x1024_8 dut (.clk0(clk0), .csb0(csb0), .web0(web0),
        .wmask0(wmask0), .addr0({1'b0, addr0}), .din0({1'b0, din0}),
        .spare_wen0(1'b0), .dout0({spare_dout, dout0}));
endmodule}
close $file
read_verilog measure_wrapper.v
link_design measure_wrapper
set ::env(SDC) [file join $bench single_port.sdc]
read_sdc $::env(SDC)
read_vcd -scope single_port_activity/dut $::env(ACTIVITY_VCD)
report_activity_annotation
report_power -digits 6
report_checks -path_delay max
report_check_types -min_period
source [file join $bench .. orram setup_period.tcl]
