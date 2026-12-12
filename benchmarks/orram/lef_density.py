#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure a single-port, byte-masked DFFRAM or ORRAM macro from its exported LEF."""

import argparse
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def measure_lef(path, words):
    lef = path.read_text()
    macros = re.findall(r"^\s*MACRO\s+(\S+)\s*$", lef, re.MULTILINE)
    sizes = re.findall(r"^\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", lef, re.MULTILINE)
    if len(macros) != 1 or len(sizes) != 1:
        raise ValueError("expected a single macro and SIZE in the LEF")

    buses = defaultdict(set)
    for name, index in re.findall(
        r"^\s*PIN\s+(\w+)(?:\[(\d+)\])?\s*$", lef, re.MULTILINE
    ):
        buses[name].add(int(index) if index else 0)
    if "Di0" in buses:
        generator, data_in, data_out, address, enables = (
            "DFFRAM",
            "Di0",
            "Do0",
            "A0",
            "WE0",
        )
    else:
        generator, data_in, data_out, address, enables = (
            "ORRAM",
            "D",
            "Q",
            "addr_rw",
            "we",
        )
    bits = len(buses[data_in])
    if words < 2 or bits < 8 or bits % 8:
        raise ValueError("expected at least two words and byte-wide data lanes")
    shape = re.fullmatch(r"RAM(\d+)(?:x(\d+))?", macros[0])
    if shape and (int(shape[1]) != words or (shape[2] and int(shape[2]) != bits)):
        raise ValueError(f"{macros[0]} disagrees with the requested {words} x {bits}")
    for bus, width in (
        (data_in, bits),
        (data_out, bits),
        (address, (words - 1).bit_length()),
        (enables, bits // 8),
    ):
        if buses[bus] != set(range(width)):
            raise ValueError(f"expected {width} consecutive pins on {bus}")
    width, height = map(Decimal, sizes[0])
    if min(width, height) <= 0:
        raise ValueError("expected positive macro dimensions")
    density = words * bits * 1_000_000 / (width * height)
    return generator, macros[0], bits, width, height, density


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lef", type=Path)
    parser.add_argument(
        "--words", required=True, type=int, help="actual logical word count"
    )
    args = parser.parse_args()
    try:
        generator, macro, bits, width, height, density = measure_lef(
            args.lef, args.words
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.lef}: {exc}\n")
    print(
        f"{generator} {macro}: {args.words} x {bits}, {width} x {height} um, {density:.2f} bits/mm^2"
    )


if __name__ == "__main__":
    main()
