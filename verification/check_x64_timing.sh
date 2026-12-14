#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -eo pipefail
cd "$(dirname "$0")/.."
words=${WORDS:-32}
latch=${USE_LATCH:-1}
cells="${PDK_ROOT:?Set PDK_ROOT to the installed SKY130A PDK root}/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
platform=platforms/sky130A/sky130_fd_sc_hd
sources=("$platform/block_definitions.v" models/ram/model.v)
flags=()
case "$words:$latch" in
    32:1)
        top=RAM32_1RW1R
        flags=(-DDFFRAM_X64_DUAL -DDFFRAM_RAM32X64_LOCAL_READ)
        sources+=("$platform/ram16_local_read.v")
        ;;
    512:1) top=RAM512; flags=(-DDFFRAM_RAM512_DELAY_DATA) ;;
    512:0) top=RAM512 ;;
    *) echo "Use 32x64 1RW1R latch or 512x64 1RW latch/flip-flop." >&2; exit 2 ;;
esac
if [[ -n ${GATE_NETLIST:-} ]]; then
    sources=("$GATE_NETLIST")
    flags+=(-DDFFRAM_GATE_LEVEL)
fi
image=$(mktemp)
trap 'rm -f -- "$image"' EXIT
iverilog -g2012 -DFUNCTIONAL "${flags[@]}" "-DDFFRAM_TEST_RAM=$top" -I "$cells" \
    -s x64_timing "-Px64_timing.WORDS=$words" "-Px64_timing.USE_LATCH=$latch" \
    -o "$image" "$cells/primitives.v" verification/tests/x64_timing.v "${sources[@]}"
vvp "$image"
