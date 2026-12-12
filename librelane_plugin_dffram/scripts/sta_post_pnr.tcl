# SPDX-License-Identifier: Apache-2.0
# Dots are literal characters in DFFRAM's flattened Verilog instance names.
# Use a slash for hierarchy when LibreLane invokes OpenSTA's native SDF writer.
rename write_sdf dffram_native_write_sdf
proc write_sdf {args} {
    set divider [lsearch -exact $args -divider]
    if {$divider >= 0} {
        set args [lreplace $args $divider [expr {$divider + 1}]]
    }
    dffram_native_write_sdf -divider / {*}$args
}
source [file join $::env(SCRIPTS_DIR) openroad sta corner.tcl]
