#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -ne 4 ]; then
    echo "usage: $0 dffram|dffram-local|orram|registered-orram WORDS ROUTED_DIR RESULTS_DIR" >&2
    exit 2
fi
kind=$1
WORDS=$2
bench=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
route=$(CDPATH= cd -- "$3" && pwd)
mkdir -p "$4"
cd "$4"
case $kind in
    dffram|dffram-local) TOP=RAM${WORDS}_1RW1R; set -- ;;
    orram) TOP=RAM${WORDS}x32; set -- -DORRAM ;;
    registered-orram) TOP=RAM${WORDS}x32; set -- -DORRAM -DREGISTERED_ORRAM ;;
    *) echo "unknown macro kind: $kind" >&2; exit 2 ;;
esac
NETLIST=$route/ram.v
ROUTED_ODB=$route/ram.odb
SDC=$bench/dual_port.sdc
export TOP NETLIST ROUTED_ODB SDC WORDS
export SWEEP_SETUP_PERIOD=1
cells=${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}/sky130A/libs.ref/sky130_fd_sc_hd/verilog
if [ "$kind" != orram ]; then
    dut=$TOP
    if [ "$kind" = registered-orram ]; then dut=registered_port_names; fi
    iverilog -g2012 -DFUNCTIONAL -DDFFRAM_GATE_LEVEL "-DDFFRAM_TEST_RAM=$dut" \
        "-DORRAM_TOP=$TOP" "-DORRAM_WORDS=$WORDS" -I "$cells" -s dual_port_reads \
        "-Pdual_port_reads.WORDS=$WORDS" -o directed.vvp "$cells/primitives.v" \
        "$bench/../../verification/tests/dual_port_reads.v" "$bench/registered_port_names.v" "$NETLIST"
    vvp directed.vvp > directed.log
fi
iverilog -g2012 -DFUNCTIONAL "$@" "-DRAM_TOP=$TOP" -I "$cells" \
    -s dual_port_activity "-Pdual_port_activity.WORDS=$WORDS" -o activity.vvp \
    "$cells/primitives.v" "$bench/dual_port_activity.v" "$NETLIST"
vvp activity.vvp > simulation.log
if [ "$kind" = dffram-local ]; then
    # Every local read-tree net has a single driver. Use the full VCD directly.
    if grep -Eq 'sky130_fd_sc_hd__(ebuf|einv)' "$NETLIST"; then
        echo "Unexpected tristate drivers on a local read tree" >&2
        exit 1
    fi
else
    python3 "$bench/tristate_activity.py" "$NETLIST" activity.vcd drivers.tsv > driver-counts.log
fi
for RC in nom min max; do
    SPEF=$PWD/$RC.spef
    export RC SPEF
    openroad -threads 2 -no_init -exit "$bench/extract_spef.tcl" > "$RC-extract.log" 2>&1
    for PVT in tt_025C_1v80 ss_100C_1v60 ff_n40C_1v95; do
        export PVT
        unset ACTIVITY_VCD TRISTATE_ACTIVITY
        if [ "${POWER_ALL_CORNERS:-0}" = 1 ] || { [ "$RC" = nom ] && [ "$PVT" = tt_025C_1v80 ]; }; then
            ACTIVITY_VCD=$PWD/activity.vcd
            export ACTIVITY_VCD
            if [ "$kind" != dffram-local ]; then
                export TRISTATE_ACTIVITY=$PWD/drivers.tsv
            fi
        fi
        openroad -threads 1 -no_init -exit "$bench/sta_from_spef.tcl" > "$PVT-$RC.log" 2>&1
        if [ "$kind" = dffram-local ]; then
            # Repeat with the compiler SDC. The comparison SDC does not set
            # the macro's 0.75 ns slew, 0.20 pF load and 10-load limits.
            (
                unset SWEEP_SETUP_PERIOD ACTIVITY_VCD
                SDC="$route/ram.sdc" openroad -threads 1 -no_init -exit \
                    "$bench/sta_from_spef.tcl" > "producer-$PVT-$RC.log" 2>&1
            )
        fi
    done
done
