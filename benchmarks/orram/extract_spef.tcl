# SPDX-License-Identifier: Apache-2.0
# Extract one SKY130A RC corner in a fresh OpenROAD process.
set rules [file join $::env(PDK_ROOT) sky130A libs.tech openlane rules.openrcx.sky130A.$::env(RC).calibre]
read_db $::env(ROUTED_ODB)
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $rules
write_spef $::env(SPEF)
