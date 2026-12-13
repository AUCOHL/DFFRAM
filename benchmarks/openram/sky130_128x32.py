# SPDX-License-Identifier: Apache-2.0
word_size = 32
num_words = 128
write_size = 8
num_rw_ports = 1
num_r_ports = 1
num_w_ports = 0
tech_name = "sky130"
nominal_corner_only = True
route_supplies = "ring"
uniquify = True
analytical_delay = True
# Run the recorded PDK DRC separately on the emitted GDS.
check_lvsdrc = False
use_nix = False
output_name = "sky130_sram_512byte_1rw1r_32x128_8"
output_path = "layout128"
