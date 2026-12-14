#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Simulate the gates exported from the routed design, then extract and measure it.
set -eu
if [ "$#" -ne 3 ]; then
    echo "usage: $0 dffram|orram ROUTED_DIR RESULTS_DIR" >&2
    exit 2
fi
bench=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
route=$(CDPATH= cd -- "$2" && pwd)
results=$3
case $1 in
    dffram) TOP=RAM1024; set -- ;;
    orram) TOP=RAM1024x32; set -- -DORRAM ;;
    *) echo "Expected dffram or orram" >&2; exit 2 ;;
esac
mkdir -p "$results"
cd "$results"
cells=${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}/sky130A/libs.ref/sky130_fd_sc_hd/verilog
NETLIST=$route/ram.v
ROUTED_ODB=$route/ram.odb
SDC=$bench/single_port.sdc
export TOP NETLIST ROUTED_ODB SDC SWEEP_SETUP_PERIOD=1 ACTIVITY_SCOPE=single_port_activity/dut

iverilog -g2012 -DFUNCTIONAL "$@" "-DRAM_TOP=$TOP" -I "$cells" \
    -s single_port_activity -o activity.vvp "$cells/primitives.v" \
    "$bench/single_port_activity.v" "$NETLIST"
vvp activity.vvp > workload.log
python3 "$bench/../orram/tristate_activity.py" "$NETLIST" activity.vcd drivers.tsv > driver-counts.log
for RC in nom min max; do
    SPEF="$PWD/$RC.spef"
    export RC SPEF
    openroad -threads 2 -no_init -exit "$bench/../orram/extract_spef.tcl" > "$RC-extract.log" 2>&1
    for PVT in tt_025C_1v80 ss_100C_1v60 ff_n40C_1v95; do
        export PVT
        unset ACTIVITY_VCD TRISTATE_ACTIVITY
        if [ "$RC" = nom ] && [ "$PVT" = tt_025C_1v80 ]; then
            ACTIVITY_VCD=$PWD/activity.vcd
            TRISTATE_ACTIVITY=$PWD/drivers.tsv
            export ACTIVITY_VCD TRISTATE_ACTIVITY
        fi
        openroad -threads 1 -no_init -exit "$bench/../orram/sta_from_spef.tcl" > "$PVT-$RC.log" 2>&1
    done
done
