# SPDX-License-Identifier: Apache-2.0
# Reproduce the paths from the Microwatt parent through all 64 RAM512 write inputs.
set parent $::env(MICROWATT_ROOT)
set lib $::env(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $lib
foreach ref {Microwatt_FP_DFFRFile multiply_add_64x64 RAM32_1RW1R RAM512 user_project_wrapper} {
    if {$ref eq "RAM512" && [info exists ::env(RAM512_VIEWS)]} {
        read_verilog $::env(RAM512_VIEWS)/pnl/RAM512.pnl.v
    } else {
        read_verilog $parent/verilog/gl/$ref.v
    }
}
link_design user_project_wrapper
read_sdc $parent/sdc/user_project_wrapper.sdc
read_spef $parent/spef/user_project_wrapper.spef
foreach ref {Microwatt_FP_DFFRFile multiply_add_64x64 RAM32_1RW1R RAM512} {
    set cells [get_cells -filter "ref_name == $ref" *]
    set expected [dict get {Microwatt_FP_DFFRFile 1 multiply_add_64x64 2 RAM32_1RW1R 2 RAM512 1} $ref]
    if {[llength $cells] != $expected} {error "Expected $expected occurrences of $ref"}
    foreach cell $cells {
        set name [get_full_name $cell]
        if {$ref eq "RAM512" && [info exists ::env(RAM512_VIEWS)]} {
            set spef $::env(RAM512_VIEWS)/spef/nom/RAM512.nom.spef
        } else {
            set spef $parent/spef/$ref.spef
        }
        read_spef -path $name $spef
        if {$ref eq "RAM512"} {set ram $cell}
    }
}
set inputs [get_pins -of_objects $ram -filter "name =~ Di0*"]
puts "RAM_INPUTS [llength $inputs]"
if {[llength $inputs] != 64} {error "Did not find 64 RAM512 data pins"}
report_checks -path_delay min -through $inputs -group_count 3 -endpoint_count 1 -digits 5
report_checks -path_delay max -through $inputs -group_count 1 -digits 5
report_parasitic_annotation
exit
