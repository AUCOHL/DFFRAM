#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -ne 5 ]; then
    echo "usage: $0 WORDS TOP BEHAVIORAL_VERILOG TT_LIBERTY RESULTS_DIR" >&2
    exit 2
fi
WORDS=$1
TOP=$2
model=$(realpath "$3")
MACRO_LIB=$(realpath "$4")
bench=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}"
export WORDS TOP MACRO_LIB
mkdir -p "$5"
cd "$5"
verilator --binary --timing --trace --timescale 1ns/1ps -Wno-fatal \
    --top-module dual_port_activity -DOPENRAM "-DRAM_TOP=$TOP" "-GWORDS=$WORDS" \
    "$bench/../orram/dual_port_activity.v" "$model" > build.log 2>&1
obj_dir/Vdual_port_activity > simulation.log
grep -F 'Passed ' simulation.log
sta -no_init -exit "$bench/measure.tcl" > sta.log 2>&1
grep -E '^Total |^SETUP_PERIOD ' sta.log
