#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -ne 3 ]; then
    echo "usage: $0 WORDS VIEWS_DIRECTORY RESULTS_DIRECTORY" >&2
    exit 2
fi
words=$1
views=$(CDPATH= cd -- "$2" && pwd)
bench=$(CDPATH= cd -- "$(dirname -- "$0")/../orram" && pwd)
PDK_ROOT=$(CDPATH= cd -- "${PDK_ROOT:?set PDK_ROOT to the GF180 PDK directory}" && pwd)
scl=gf180mcu_fd_sc_mcu7t5v0
BENCH_CELL_LIB_DIR=$PDK_ROOT/gf180mcuD/libs.ref/$scl
TOP=RAM${words}_1RW1R
NETLIST=$views/nl/$TOP.nl.v
SDC=$views/sdc/$TOP.sdc
SPEF=$views/spef/nom/$TOP.nom.spef
PVT=tt_025C_5v00
export PDK_ROOT BENCH_CELL_LIB_DIR TOP NETLIST SDC SPEF PVT
mkdir -p "$3"
cd "$3"
make -C "$bench/../../verification" gate-level PDK=gf180mcuD SCL="$scl" \
    WORDS="$words" VARIANT=1RW1R GATE_NETLIST="$NETLIST" > directed.log
iverilog -g2012 -DFUNCTIONAL "-DRAM_TOP=$TOP" "-DDFFRAM_CELL_MODEL=\"$scl.v\"" \
    -I "$BENCH_CELL_LIB_DIR/verilog" -s dual_port_activity \
    "-Pdual_port_activity.WORDS=$words" -o workload.vvp \
    "$BENCH_CELL_LIB_DIR/verilog/primitives.v" "$bench/dual_port_activity.v" "$NETLIST"
vvp workload.vvp > workload.log
ACTIVITY_VCD=$PWD/activity.vcd
TRISTATE_ACTIVITY=$PWD/drivers.tsv
export ACTIVITY_VCD TRISTATE_ACTIVITY
python3 "$bench/tristate_activity.py" --gf180 "$NETLIST" "$ACTIVITY_VCD" "$TRISTATE_ACTIVITY" > drivers.log
openroad -threads 1 -no_init -exit "$bench/sta_from_spef.tcl" > power.log 2>&1
grep -F 'Passed ' workload.log
grep -A10 '^POWER_WITH_SELECTED_DRIVER_ACTIVITY' power.log
