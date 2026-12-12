#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -ne 4 ]; then
    echo "usage: $0 WORDS COLUMN_MUX auto|positive OUTPUT_DIR" >&2
    exit 2
fi
bench=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PDK_ROOT=$(CDPATH= cd -- "${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}" && pwd)
cells=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/verilog
WORDS=$1
COLUMN_MUX=$2
unset ORRAM_CELLS ROUTED_LEF ROUTED_PREFIX CELL_AREAS PIN_SPANS BEHAVIORAL_VERILOG
case $3 in
    auto) unset ORRAM_STORAGE ;;
    positive) export ORRAM_STORAGE=sky130_fd_sc_hd__dlxtp_1 ;;
    *) echo "expected auto or positive for latch selection" >&2; exit 2 ;;
esac
export PDK_ROOT WORDS COLUMN_MUX BITS=32 USE_LATCH=1 READ_PORTS=1 PLACED_NETLIST=placed.v
mkdir -p "$4"
cd "$4"
openroad -threads 1 -no_init -exit "$bench/outline.tcl" > placement.log 2>&1
iverilog -g2012 -DFUNCTIONAL -DORRAM "-DRAM_TOP=RAM${WORDS}x32" -I "$cells" \
    -s dual_port_activity "-Pdual_port_activity.WORDS=$WORDS" -o gates.vvp \
    "$cells/primitives.v" "$bench/dual_port_activity.v" placed.v
vvp gates.vvp
