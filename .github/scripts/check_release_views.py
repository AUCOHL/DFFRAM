#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the macro interfaces in the downloaded release against the hardening matrix."""

import argparse
import math
import re
from pathlib import Path

import klayout.db as kdb
import yaml


def bus(name, width):
    return {name} if width == 1 else {f"{name}[{i}]" for i in range(width)}


def interface(words, width, variant):
    address = (words - 1).bit_length()
    if variant == "2R1W":
        top = "DFFRF_2R1W"
        ports = dict(
            CLK=1,
            WE=1,
            DA=width,
            DB=width,
            DW=width,
            RA=address,
            RB=address,
            RW=address,
        )
    elif variant in ("DEFAULT", "1RW1R"):
        top = f"RAM{words}" + ("_1RW1R" if variant == "1RW1R" else "")
        ports = dict(CLK=1, EN0=1, WE0=width // 8, A0=address, Di0=width, Do0=width)
        if variant == "1RW1R":
            ports.update(EN1=1, A1=address, Do1=width)
    else:
        raise ValueError(f"Unknown RAM variant {variant}")
    return top, set().union(*(bus(name, bits) for name, bits in ports.items()))


def check_pins(path, actual, expected):
    signals = set(actual) - {"VPWR", "VGND"}
    if signals != expected:
        missing, extra = sorted(expected - signals), sorted(signals - expected)
        raise ValueError(f"{path}: missing pins {missing}, unexpected pins {extra}")


def check_outline(path, actual, expected):
    if not all(math.isclose(a, b, abs_tol=0.001) for a, b in zip(actual, expected)):
        raise ValueError(f"{path}: outline {actual} differs from LEF {expected} µm")


def match(path, text, pattern):
    result = re.search(pattern, text, re.MULTILINE)
    if result is None:
        raise ValueError(f"{path}: missing or malformed {pattern}")
    return result


def check_configuration(directory, words, width, variant):
    top, expected = interface(words, width, variant)
    path = directory / "lef" / f"{top}.lef"
    lef = path.read_text()
    match(path, lef, rf"^MACRO {top}\s*$")
    check_pins(path, re.findall(r"^\s*PIN\s+(\S+)", lef, re.MULTILINE), expected)
    size = match(path, lef, r"^\s*SIZE ([\d.]+) BY ([\d.]+) ;").groups()
    outline = tuple(map(float, size))

    path = directory / "def" / f"{top}.def"
    design = path.read_text()
    match(path, design, rf"^DESIGN {top} ;")
    dbu = int(match(path, design, r"^UNITS DISTANCE MICRONS (\d+) ;")[1])
    bounds = match(
        path, design, r"^DIEAREA \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \) ;"
    )
    x0, y0, x1, y1 = map(int, bounds.groups())
    check_outline(path, ((x1 - x0) / dbu, (y1 - y0) / dbu), outline)
    pins = match(path, design, r"^PINS \d+ ;\s*([\s\S]*?)^END PINS")[1]
    check_pins(path, re.findall(r"^\s*-\s+(\S+)\s+\+", pins, re.MULTILINE), expected)

    for view in ("nl", "pnl"):
        path = directory / view / f"{top}.{view}.v"
        netlist = path.read_text()
        match(path, netlist, rf"^module {top}\s*\(")
        pins = set()
        for left, right, name in re.findall(
            r"^\s*(?:input|output|inout)\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;",
            netlist,
            re.MULTILINE,
        ):
            if left:
                low, high = sorted((int(left), int(right)))
                pins.update(f"{name}[{i}]" for i in range(low, high + 1))
            else:
                pins.add(name)
        check_pins(path, pins, expected)

    libraries = sorted((directory / "lib").glob("*/*.lib"))
    if not libraries:
        raise ValueError(f"{directory}: missing Liberty views")
    for path in libraries:
        liberty = path.read_text()
        match(path, liberty, rf'^\s*cell\s*\(\s*"{top}"\s*\)')
        check_pins(
            path,
            re.findall(r'^\s*pin\s*\(\s*"([^"]+)"\s*\)', liberty, re.MULTILINE),
            expected,
        )

    streams = [directory / "gds" / f"{top}.gds"]
    for view in ("klayout_gds", "mag_gds"):
        streams.extend((directory / view).glob("*.gds"))
    # Magic labels internal nets on the same GDS layers as the macro ports.
    port_names = {pin.partition("[")[0] for pin in expected}
    port_label = re.compile(r"(?:" + "|".join(sorted(port_names)) + r")(?:\[\d+\])?")
    for path in streams:
        layout = kdb.Layout()
        layout.read(str(path))
        cell = layout.top_cell()
        if cell is None or cell.name != top:
            raise ValueError(f"{path}: expected top cell {top}")
        labels = {
            shape.text.string
            for layer in layout.layer_indexes()
            for shape in cell.shapes(layer).each()
            if shape.is_text()
        }
        check_pins(
            path, (label for label in labels if port_label.fullmatch(label)), expected
        )
        box = cell.dbbox()
        check_outline(path, (box.width(), box.height()), outline)
    print(
        f"{directory.name}: {top}, {len(expected)} signal pins, {len(libraries)} Liberty and {len(streams)} GDS views"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    workflow = Path(__file__).resolve().parents[1] / "workflows" / "main.yml"
    matrix = yaml.safe_load(workflow.read_text())["jobs"]["harden"]["strategy"][
        "matrix"
    ]["include"]
    expected = {
        f"{row['count']}x{row['width']}_{row['variant']}": row for row in matrix
    }
    actual = {path.name for path in args.directory.iterdir()}
    if actual != expected.keys():
        raise ValueError(
            f"Release configurations differ: missing {sorted(expected.keys() - actual)}, extra {sorted(actual - expected.keys())}"
        )
    for name, row in expected.items():
        check_configuration(
            args.directory / name, int(row["count"]), int(row["width"]), row["variant"]
        )


if __name__ == "__main__":
    main()
