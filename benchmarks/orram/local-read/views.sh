#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Use standalone OpenSTA 3.1.0 for both writing and checking the SDF.
set -eu
if [ "$#" -ne 3 ]; then
    echo "usage: $0 WORDS ROUTED_DIR NEW_MODELS_DIR" >&2
    exit 2
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
route=$(CDPATH= cd -- "$2" && pwd)
top=RAM${1}_1RW1R
scl=sky130_fd_sc_hd
libdir=${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}/sky130A/libs.ref/$scl/lib
export TOP=$top NETLIST="$route/ram.v" SDC="$route/ram.sdc"
mkdir "$3"
for rc in min nom max; do
    export SPEF="$route/measured/$rc.spef"
    for pvt in ff_n40C_1v95 tt_025C_1v80 ss_100C_1v60; do
        corner=${rc}_$pvt
        name=${top}__$corner
        mkdir -p "$3/lib/$corner" "$3/sdf/$corner"
        export LIBERTY="$libdir/${scl}__$pvt.lib"
        export SDF="$3/sdf/$corner/$name.sdf" MODEL="$3/lib/$corner/$name.lib"
        sta -no_init -no_splash -exit "$here/write_views.tcl" > "$3/$corner.log" 2>&1
        grep -qx "WROTE_TIMING_MODEL $top" "$3/$corner.log"
        grep -qx 'Found 0 unannotated drivers.' "$3/$corner.log"
        grep -qx 'Found 0 partially unannotated drivers.' "$3/$corner.log"
        if grep -q '(VIOLATED)' "$3/$corner.log"; then
            echo "Timing violation in $3/$corner.log" >&2
            exit 1
        fi
        sta -no_init -no_splash -exit "$here/../../../verification/check_sdf.tcl" > "$3/$corner.sdf.log" 2>&1
        # There are no tristate arcs in these designs. Require complete coverage.
        awk '/^SDF_COVERAGE / { if ($3 != $4 || !$3) exit 1; n++ }
             END { if (n != 3) exit 1 }' "$3/$corner.sdf.log"
        echo "$name passed"
    done
done
