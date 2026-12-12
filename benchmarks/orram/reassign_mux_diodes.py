#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reassign existing SKY130 HD mux diode sites in a banked post-PDN DEF."""

import argparse
import csv
import re
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

CELL = re.compile(
    r"^(?P<head>\s*-\s+(?P<name>\S+)\s+sky130_fd_sc_hd__\w+\s+"
    + r"\+ (?:PLACED|FIXED) \( )(?P<x>-?\d+) (?P<y>-?\d+) \) (?P<orient>\w+) ;",
    re.MULTILINE,
)
MUX_DIODE = re.compile(
    r"(?P<mux>(?:.*\.)?Do[01]MUX\.M\[(?P<byte>\d+)\])"
    + r"\.DIODE_A(?P<input>[0-3])MUX\[(?P<bit>\d+)\]"
)
DEVICE = re.compile(
    r"^\s*sky130_fd_sc_hd__(?:diode_2|mux[24]_\d+)\s+\\([^\s]+)\s+\((.*?)\);",
    re.MULTILINE | re.DOTALL,
)
PIN = re.compile(r"\.(DIODE|A[0-3])\(\s*\\?([^\s)]+)\s*\)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", type=int)
    parser.add_argument("def_file", type=Path)
    parser.add_argument("netlist", type=Path)
    parser.add_argument(
        "antenna_csv", type=Path, help="The previous trial's per-net CSV"
    )
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()

    design = args.def_file.read_text()
    dbu = int(re.search(r"^UNITS DISTANCE MICRONS (\d+) ;", design, re.MULTILINE)[1])
    start = design.index("COMPONENTS ")
    end = design.index("END COMPONENTS", start)
    components = design[start:end]
    sites = {
        match["name"].replace("\\", ""): (
            int(match["x"]),
            int(match["y"]),
            match["orient"],
        )
        for match in CELL.finditer(components)
    }
    connections = {
        name: dict(PIN.findall(body))
        for name, body in DEVICE.findall(args.netlist.read_text())
    }
    with args.antenna_csv.open() as source:
        flagged = {
            row["worst_pin"]: row
            for row in csv.DictReader(source)
            if row["layout"] == "trial" and int(row["words"]) == args.words
        }
    if not flagged:
        parser.error("No paired-diode trial in the supplied CSV for this depth.")

    diodes, gates, ratios = [], [], []
    for name in sorted(sites):
        match = MUX_DIODE.fullmatch(name)
        if not match:
            continue
        bit = int(match["bit"])
        gate = f'{match["mux"]}.MUX[{bit % 8}]'
        pin = f'A{match["input"]}'
        net = connections[name]["DIODE"]
        if bit // 8 != int(match["byte"]) or connections[gate][pin] != net:
            raise ValueError(f"{name} and {gate}/{pin} do not match the input netlist")
        rule = flagged.get(f"{gate}/{pin}")
        if rule and rule["net"] != net:
            raise ValueError(f"The antenna CSV and netlist disagree on {gate}/{pin}")
        diodes.append(name)
        gates.append(gate)
        ratios.append(float(rule["multiple"]) if rule else 0.0)
    if not diodes or not any(ratios):
        parser.error(
            "The placement and antenna report have no matching mux-data receivers."
        )

    original = np.array([sites[name][:2] for name in diodes])
    receivers = np.array([sites[name][:2] for name in gates])
    distance = np.abs(receivers[:, None, :] - original[None, :, :]).sum(axis=2)
    # An antenna ratio of 2 gives its receiver three times the unit distance cost.
    # Prefer the current position when the weighted costs tie.
    cost = (
        distance * (1.0 + np.array(ratios)[:, None])
        + (1.0 - np.eye(len(diodes))) * 0.001
    )
    rows, slots = linear_sum_assignment(cost)
    if not np.array_equal(rows, np.arange(len(diodes))):
        raise ValueError("No complete assignment of diode sites")
    new_site = {diodes[i]: sites[diodes[slots[i]]] for i in rows}

    def replace_cell(match):
        location = new_site.get(match["name"].replace("\\", ""))
        if location is None:
            return match[0]
        x, y, orient = location
        return f'{match["head"]}{x} {y} ) {orient} ;'

    args.outdir.mkdir(parents=True, exist_ok=True)
    output = args.outdir / args.def_file.name
    if output.resolve() == args.def_file.resolve():
        parser.error("Choose a different directory for the comparison layout.")
    output.write_text(
        design[:start] + CELL.sub(replace_cell, components) + design[end:]
    )
    with (args.outdir / "assignments.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            (
                "diode",
                "receiver",
                "worst_ratio",
                "site_from",
                "distance_before_um",
                "distance_after_um",
            )
        )
        for i, slot in zip(rows, slots):
            writer.writerow(
                (
                    diodes[i],
                    gates[i],
                    ratios[i],
                    diodes[slot],
                    distance[i, i] / dbu,
                    distance[i, slot] / dbu,
                )
            )


if __name__ == "__main__":
    main()
