#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
sky=platforms/sky130A/sky130_fd_sc_hd
for words in 8 32 128; do
    for latch in 0 1; do
        for port in single dual; do
            top=RAM$words
            flags=("-DDFFRAM_TEST_RAM=$top")
            if [[ $port == dual ]]; then top=${top}_1RW1R; flags=("-DDFFRAM_TEST_RAM=$top" -DTEST_DUAL); fi
            for model in structural behavioral; do
                sources=(models/ram/behavioral.v)
                if [[ $model == structural ]]; then
                    sources=("$sky/sky130_fd_sc_hd.v" "$sky/block_definitions.v" models/ram/model.v)
                fi
                iverilog -g2012 -DFUNCTIONAL "${flags[@]}" -s model_trace \
                    "-Pmodel_trace.WORDS=$words" "-Pmodel_trace.LATCH=$latch" \
                    -o "$work/sim" "${sources[@]}" verification/tests/model_trace.v
                vvp "$work/sim" > "$work/$model"
            done
            if ! diff -u "$work/structural" "$work/behavioral"; then
                echo "$top, USE_LATCH=$latch differs" >&2
                exit 1
            fi
        done
    done
done
echo 'Behavioral and standard-cell outputs match at 8, 32 and 128 words for both storage types and ports.'
