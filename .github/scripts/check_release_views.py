#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the macro interfaces in the downloaded release against the hardening matrix."""

import argparse
import hashlib
import json
import math
import re
import tarfile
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


def check_local_read(directory, top):
    """Bind the release to the exact routed files tested by the hardening job."""
    reference = (
        Path(__file__).resolve().parents[2]
        / "benchmarks"
        / "orram"
        / "local-read"
        / f"{top}-views.tar.xz"
    )
    with tarfile.open(reference, "r:xz") as bundle:
        checksums = bundle.extractfile(f"{top}/SHA256SUMS").read()
    if (directory / "SHA256SUMS").read_bytes() != checksums:
        raise ValueError(f"{top}: checksum list differs from the verified bundle")

    # Check completeness too. sha256sum -c alone accepts extra or stale files.
    files = {
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    }
    expected = {"SHA256SUMS"}
    for row in checksums.decode().splitlines():
        digest, name = row.split("  ", 1)
        if name not in files or name in expected:
            raise ValueError(f"{top}: missing or duplicate file {name}")
        path = directory / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{top}: changed view {name}")
        expected.add(name)
    if files != expected:
        raise ValueError(f"{top}: unexpected files {sorted(files - expected)}")

    manifest = json.loads((directory / "manifest.json").read_text())
    verified = manifest["verified"]
    (macro,) = yaml.safe_load((directory / "macro.yaml").read_text())["macros"]
    verdict = macro["signoff"]
    if (
        manifest["macro"] != top
        or manifest["process"] != "sky130A/sky130_fd_sc_hd"
        or verdict["pass"] is not True
        or verdict["failures"] != []
        or verified["sipath_pass"] is not True
        or verified["all_nets_routed"] is not True
        or verified["sipath_netgen_match"] is not True
        or verified["sipath_klayout_lvs_match"] is not True
        or verified["rtl_all_masks"] != "pass"
        or verified["routed_all_masks"] != "pass"
        or any(
            verified[key] != 0
            for key in (
                "antenna_nets",
                "antenna_pins",
                "independent_routing_drc",
                "magic_drc",
                "klayout_drc",
                "klayout_density",
                "streamout_xor",
                "lvs_errors",
                "sipath_slew",
                "sipath_cap",
                "sipath_fanout",
            )
        )
        or not 0 < verified["antenna_peak_multiple"] <= 1
        or verified["setup_hold_drv_corners"] != 9
        or verified["linked_liberty_corners"] != 9
        or verified["sdf_readback_corners"] != 9
    ):
        raise ValueError(f"{top}: missing or failed SKY130 1RW1R signoff")

    corners = {}
    for pvt in ("ff_n40C_1v95", "tt_025C_1v80", "ss_100C_1v60"):
        for rc in ("min", "nom", "max"):
            corner = f"{rc}_{pvt}"
            stem = f"{corner}/{top}__{corner}"
            corners[f"{pvt[:2]}_{rc}"] = f"lib/{stem}.lib"
            if f"sdf/{stem}.sdf" not in files or f"spef/{rc}/{top}.spef" not in files:
                raise ValueError(f"{top}: incomplete timing views at {corner}")
    if macro["lib"] != corners or not set(corners.values()) <= files:
        raise ValueError(f"{top}: incorrect siPath timing corner mapping")
    for key, view in (("lef", "lef"), ("gds", "gds"), ("cdl", "spice")):
        if macro[key] != f"{view}/{top}.{view}" or macro[key] not in files:
            raise ValueError(f"{top}: wrong or missing siPath {key} view")


def check_configuration(directory, words, width, variant):
    top, expected = interface(words, width, variant)
    if variant == "1RW1R":
        check_local_read(directory, top)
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
    # These artifacts share their hardening jobs with the x32 single-port RAMs.
    for words in (128, 256):
        expected[f"{words}x32_1RW1R"] = dict(count=words, width=32, variant="1RW1R")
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
