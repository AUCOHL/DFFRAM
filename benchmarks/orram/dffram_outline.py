#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Print die dimensions and bit density after the second PlaceRAM pass."""

import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path


def measure(run):
    config = json.loads((run / "resolved.json").read_text())
    words, bits = map(int, config["RAM_SIZE"].split("x"))
    if config["BUILDING_BLOCKS"] != "ram" or config["DESIGN_NAME"] != f"RAM{words}":
        raise ValueError(f"{run} is outside the single-port RAM comparison")
    states = list(run.glob("*-dffram-placeram-1/state_out.json"))
    if len(states) != 1:
        raise ValueError("expected one completed second PlaceRAM pass")
    metrics = json.loads(states[0].read_text())["metrics"]
    x0, y0, x1, y1 = map(Decimal, metrics["design__die__bbox"].split())
    w, h = x1 - x0, y1 - y0
    latch = dict(p.split("=") for p in config["SYNTH_PARAMETERS"])["USE_LATCH"]
    placement_options = []
    if config.get("PACK_CONTROL_COLUMNS"):
        placement_options.append("packed")
    if config.get("BALANCE_MUX_ROWS"):
        placement_options.append("balanced_mux")
    layout = config.get("WORD_ROW_LAYOUT", "hierarchical")
    if layout != "hierarchical":
        placement_options.append(f"word_rows_{layout}")
    return (
        words,
        bits,
        {"0": "dff", "1": "latch"}[latch],
        "_".join(placement_options) or "default",
        (
            "inverting"
            if "DFFRAM_COMPACT_READ" in (config.get("VERILOG_DEFINES") or [])
            else "standard"
        ),
        w,
        h,
        f"{words * bits * 1_000_000 / (w * h):.2f}",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, help="LibreLane run directories")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "words",
            "bits",
            "storage",
            "placement",
            "read_drivers",
            "width_um",
            "height_um",
            "bits_mm2",
        ]
    )
    for run in args.runs:
        try:
            writer.writerow(measure(run))
        except (OSError, KeyError, ValueError) as e:
            parser.exit(1, f"{run}: {e}\n")


if __name__ == "__main__":
    main()
