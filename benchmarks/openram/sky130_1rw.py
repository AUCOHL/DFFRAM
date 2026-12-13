# SPDX-License-Identifier: Apache-2.0
import os

tech_name = "sky130"
word_size = 32
num_words = int(os.environ["OPENRAM_WORDS"])
write_size = 8
num_rw_ports = 1
num_r_ports = 0
num_w_ports = 0
num_spare_rows = 1
num_spare_cols = 1
if os.environ.get("OPENRAM_WORDS_PER_ROW"):
    words_per_row = int(os.environ["OPENRAM_WORDS_PER_ROW"])
else:
    words_per_row = None
route_supplies = "ring"
nominal_corner_only = True
check_lvsdrc = False
analytical_delay = True
uniquify = True
use_nix = False
output_name = f"sky130_sram_1rw_32x{num_words}_8"
output_path = f"single-{num_words}x32-{words_per_row or 'auto'}"
