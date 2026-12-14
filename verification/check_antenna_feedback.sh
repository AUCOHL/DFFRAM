#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run inside the compiler environment. Optional arguments select the local PDK.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
ln -s "$repo/models" "$repo/platforms" "$repo/librelane_plugin_dffram" .
runs=build/sky130A-sky130_fd_sc_hd-latch/RAM32/runs
options=(-p sky130A -s sky130_fd_sc_hd --word-rows byte --compact-read-drivers
    --pin-placement wirelength --antenna-feedback 1 --skip OpenROAD.STAPrePNR
    -c DRT_THREADS=4 --to DFFRAM.AntennaFeedback)
"$repo/dffram.py" "${options[@]}" "$@" --propose-jumpers --run-tag baseline 32x32
reports=("$runs"/baseline/*-dffram-antennafeedback)
report=${reports[0]}
test -f "$report/antenna.rpt"
test -s "$report/jumpers/ram.def"
test -s "$report/jumpers/jumps.csv"
python3 - "$report" <<'PY'
import csv
import filecmp
import json
import sys
from pathlib import Path

report = Path(sys.argv[1])
assert filecmp.cmp(report / "ram.def", "products/RAM32/def/RAM32.def", shallow=False)
metrics = json.loads((report / "or_metrics_out.json").read_text())
with (report / "receivers.csv").open() as source:
    receivers = list(csv.DictReader(source))
with (report / "other-terminals.csv").open() as source:
    others = list(csv.DictReader(source))
assert len(receivers) == metrics["dffram__antenna__placeable_pins"]
assert len(receivers) + len(others) == metrics["dffram__antenna__above_pins"]
PY
"$repo/dffram.py" "${options[@]}" "$@" --receiver-diode-map "$report/receivers.csv" \
    --run-tag receiver-pass 32x32
pdk_root=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["PDK_ROOT"])' "$runs/receiver-pass/resolved.json")
make -C "$repo/verification" gate-level WORDS=32 PDK_ROOT="$pdk_root" \
    GATE_NETLIST="$PWD/products/RAM32/nl/RAM32.nl.v"
