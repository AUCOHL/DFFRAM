#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Propose short SKY130 HD layer jumps for reported post-route antenna receivers.

The inputs are an OpenROAD-written DEF in 1000 DBU/µm and its antenna report.
The output is a candidate. Reopen it for routing DRC, antenna, extraction and LVS.
"""

import argparse
import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

if __package__:
    from .antenna_report import antenna_rules
else:
    from antenna_report import antenna_rules

NET = re.compile(r"^    - (\S+) (.*?);$", re.MULTILINE | re.DOTALL)
CELL = re.compile(
    r"^    - (\S+) \S+ \+ (?:PLACED|FIXED) \( (\d+) (\d+) \) \w+ ;$",
    re.MULTILINE,
)
WIRE = re.compile(
    r"^(?P<indent>\s*)(?P<command>\+ ROUTED|NEW) (?P<layer>li1|met[1-5]) "
    + r"(?:(?P<width>\d+) \+ SHAPE \w+ )?\( (?P<x>-?\d+) (?P<y>-?\d+)(?P<start_ext> -?\d+)? \) "
    + r"(?:\( (?P<x2>\*|-?\d+) (?P<y2>\*|-?\d+)(?P<end_ext> -?\d+)? \)|(?P<via>\w+))"
)
# SKY130 HD nominal technology LEF, distances in nm.
WIDTH = {"li1": 170, "met1": 140, "met2": 140, "met3": 300, "met4": 300, "met5": 1600}
SPACING = {"met1": 140, "met2": 140, "met3": 300, "met4": 300, "met5": 1600}


@dataclass(frozen=True)
class Transition:
    upper: str
    via: str
    cut: str
    pitch: int
    origin: int
    lower_half: tuple = (195, 195)
    upper_half: tuple = (190, 190)
    cut_clearance: int = 340
    cut_half: int = 105


TRANSITIONS = {
    "met1": Transition("met2", "M1M2_PR", "via", 460, 230, (160, 130), (130, 160), 245),
    "met2": Transition("met3", "M2M3_PR", "via2", 680, 340),
    "met3": Transition("met4", "M3M4_PR", "via3", 920, 460),
    # The via is 0.8 µm wide. Its met4 landing is 1.18 µm across and
    # the met5 wire is 1.6 µm wide, larger than the 1.42 µm via enclosure.
    "met4": Transition(
        "met5", "M4M5_PR", "via4", 3400, 1700, (590, 590), (800, 800), 1200, 400
    ),
}
VIA_LAYERS = {
    "L1M1": ("li1", "mcon", "met1"),
    "M1M2": ("met1", "via", "met2"),
    "M2M3": ("met2", "via2", "met3"),
    "M3M4": ("met3", "via3", "met4"),
    "M4M5": ("met4", "via4", "met5"),
}


def worst_receivers(report, threshold):
    worst = {}
    for rule in antenna_rules(report):
        ratio = rule.multiple
        if ratio > threshold and (rule.net not in worst or ratio > worst[rule.net][0]):
            worst[rule.net] = (ratio, rule.pin, rule.layer)
    return worst


def rectangle(a, b, margin, y_margin=None):
    if y_margin is None:
        y_margin = margin
    return (
        min(a[0], b[0]) - margin,
        min(a[1], b[1]) - y_margin,
        max(a[0], b[0]) + margin,
        max(a[1], b[1]) + y_margin,
    )


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class RoutingShapes:
    """Spatial bins for a conservative first check of metal and cut clearance."""

    def __init__(self):
        self.bins = defaultdict(list)

    @staticmethod
    def keys(layer, bounds):
        for x in range(bounds[0] // 12000, bounds[2] // 12000 + 1):
            for y in range(bounds[1] // 12000, bounds[3] // 12000 + 1):
                yield layer, x, y

    def add(self, layer, bounds, net):
        for key in self.keys(layer, bounds):
            self.bins[key].append((bounds, net))

    def clear(self, layer, bounds, ignore_net=None):
        return all(
            net == ignore_net or not overlaps(bounds, shape)
            for key in self.keys(layer, bounds)
            for shape, net in self.bins.get(key, ())
        )


@dataclass
class Segment:
    net: str
    layer: str
    start: tuple
    end: tuple
    text: str
    command: str
    indent: str
    start_ext: str
    end_ext: str


def via_layers(name):
    prefix = name.split("_")[0]
    standard = VIA_LAYERS.get(prefix)
    if standard:
        return standard, 710 if prefix == "M4M5" else 235
    power = re.match(r"via([2-5])_([3-6])_", name)
    if power:
        index = int(power[1]) - 1
        return (
            f"met{index}",
            "via" if index == 1 else f"via{index}",
            f"met{index + 1}",
        ), 950
    raise ValueError(f"Unrecognized routed via {name}")


def read_shapes(nets, supplies, failing, transitions):
    shapes = RoutingShapes()
    segments = defaultdict(list)
    net = None
    for section in (nets, supplies):
        for line in section.splitlines():
            if line.startswith("    - "):
                net = line.split()[1]
                continue
            match = WIRE.match(line)
            if not match:
                continue
            start = int(match["x"]), int(match["y"])
            layer = match["layer"]
            if match["via"] == "RECT":
                offsets = re.match(
                    r" \( (-?\d+) (-?\d+) (-?\d+) (-?\d+) \)", line[match.end() :]
                )
                if not offsets:
                    raise ValueError(f"Malformed DEF routing patch: {line}")
                dx0, dy0, dx1, dy1 = map(int, offsets.groups())
                shapes.add(
                    layer,
                    (start[0] + dx0, start[1] + dy0, start[0] + dx1, start[1] + dy1),
                    net,
                )
                continue
            if match["via"]:
                layers, radius = via_layers(match["via"])
                for via_layer in layers:
                    shapes.add(via_layer, rectangle(start, start, radius), net)
                continue
            end = (
                start[0] if match["x2"] == "*" else int(match["x2"]),
                start[1] if match["y2"] == "*" else int(match["y2"]),
            )
            width = int(match["width"] or WIDTH[layer])
            shapes.add(layer, rectangle(start, end, width // 2), net)
            if (
                net in failing
                and layer in transitions
                and start != end
                and not match["width"]
                and line[match.end() :].strip() in ("", ";")
            ):
                if start[0] == end[0] or start[1] == end[1]:
                    segments[net].append(
                        Segment(
                            net,
                            layer,
                            start,
                            end,
                            line,
                            match["command"],
                            match["indent"],
                            match["start_ext"] or "",
                            match["end_ext"] or "",
                        )
                    )
    return shapes, segments


def distance(point, a, b):
    return sum(
        max(min(lo, hi) - coord, coord - max(lo, hi), 0)
        for coord, lo, hi in zip(point, a, b)
    )


def choose_jump(
    point, layer, segments, shapes, span, nearest_segment=False, bisect=False
):
    """Try long segments near the receiver, on the upper layer's track grid."""
    transition = TRANSITIONS[layer]
    # The M1M2_PR lower enclosure is 320 × 260 nm on 340 nm met1 tracks.
    # Use its LEF dimensions so a legal adjacent wire does not block every site.
    lower_gap = tuple(dim + SPACING[layer] for dim in transition.lower_half)
    upper_gap = tuple(dim + SPACING[transition.upper] for dim in transition.upper_half)
    best = None
    for segment in segments:
        if segment.layer != layer:
            continue
        axis = int(segment.start[0] == segment.end[0])
        first, last = sorted((segment.start[axis], segment.end[axis]))
        if last - first < 8000:
            continue
        segment_distance = (
            distance(point, segment.start, segment.end) if nearest_segment else 0
        )
        first_track = (
            first + 1300 - transition.origin + transition.pitch - 1
        ) // transition.pitch
        last_track = (last - 1300 - transition.origin) // transition.pitch
        for index in range(first_track, last_track - span + 1):
            lo = transition.origin + index * transition.pitch
            hi = lo + span * transition.pitch
            if axis == 1:
                a, b = (segment.start[0], lo), (segment.start[0], hi)
            else:
                a, b = (lo, segment.start[1]), (hi, segment.start[1])
            if not shapes.clear(transition.upper, rectangle(a, b, *upper_gap)):
                continue
            if any(
                not shapes.clear(layer, rectangle(p, p, *lower_gap), segment.net)
                or not shapes.clear(
                    transition.cut, rectangle(p, p, transition.cut_clearance)
                )
                for p in (a, b)
            ):
                continue
            if bisect:
                # An earlier jump can leave a different branch of the tree
                # exposed. Prefer cutting the longest remaining run in half.
                rank = first - last, abs(first + last - lo - hi), a, b
            else:
                rank = segment_distance, distance(point, a, b), first - last, a, b
            if best is None or rank < best[0]:
                best = rank, segment, a, b
    return best[1:] if best else None


def replace_segment(segment, a, b):
    """Replace part of the original conductor by two vias and one upper conductor."""
    transition = TRANSITIONS[segment.layer]
    if segment.start > segment.end:
        a, b = b, a

    def point(xy, extension=""):
        return f"( {xy[0]} {xy[1]}{extension} )"

    lines = [
        f"{segment.command} {segment.layer} {point(segment.start, segment.start_ext)} {point(a)}",
        f"NEW {segment.layer} {point(a)} {transition.via}",
        f"NEW {transition.upper} {point(a)} {point(b)}",
        f"NEW {segment.layer} {point(b)} {transition.via}",
        f"NEW {segment.layer} {point(b)} {point(segment.end, segment.end_ext)}",
    ]
    return "\n".join(segment.indent + line for line in lines) + (
        " ;" if segment.text.rstrip().endswith(";") else ""
    )


def propose_jumpers(
    design,
    failures,
    max_layer,
    *,
    span,
    nearest_segment=False,
    all_segments=False,
    bisect=False,
):
    """Return the modified DEF text and a record of every changed segment."""
    if (
        "UNITS DISTANCE MICRONS 1000 ;" not in design
        or "sky130_fd_sc_hd__" not in design
    ):
        raise ValueError(
            "Expected an OpenROAD SKY130 HD DEF in 1000 DBU per micrometre"
        )
    transitions = {k: v for k, v in TRANSITIONS.items() if v.upper <= max_layer}
    for transition in transitions.values():
        for axis in ("X", "Y"):
            if not re.search(
                rf"^TRACKS {axis} {transition.origin} DO \d+ STEP {transition.pitch} LAYER {transition.upper} ;$",
                design,
                re.MULTILINE,
            ):
                raise ValueError(f"Unexpected {transition.upper} track grid")
    components = design[design.index("COMPONENTS ") : design.index("END COMPONENTS")]
    locations = {m[1]: (int(m[2]), int(m[3])) for m in CELL.finditer(components)}
    start = design.index("\nNETS ")
    end = design.index("\nEND NETS", start)
    nets = design[start:end]
    power = design[design.index("SPECIALNETS ") : design.index("END SPECIALNETS")]
    shapes, segments = read_shapes(nets, power, failures, transitions)
    changes = defaultdict(list)
    rows = []
    for net, (ratio, receiver, layer) in sorted(
        failures.items(), key=lambda item: -item[1][0]
    ):
        if layer not in transitions:
            continue
        point = locations[receiver.rsplit("/", 1)[0]]
        groups = (
            ([s] for s in segments[net] if s.layer == layer)
            if all_segments
            else [segments[net]]
        )
        for group in groups:
            candidate = choose_jump(
                point, layer, group, shapes, span, nearest_segment, bisect
            )
            if candidate is None:
                continue
            segment, a, b = candidate
            transition = TRANSITIONS[layer]
            shapes.add(
                transition.upper, rectangle(a, b, max(190, *transition.upper_half)), net
            )
            for position in (a, b):
                shapes.add(
                    layer,
                    rectangle(position, position, max(195, *transition.lower_half)),
                    net,
                )
                shapes.add(
                    transition.cut,
                    rectangle(position, position, transition.cut_half),
                    net,
                )
            changes[net].append((segment.text, replace_segment(segment, a, b)))
            rows.append((net, receiver, layer, ratio, *a, *b))

    def rewrite(match):
        name = match[1]
        if name not in changes:
            return match[0]
        wire = match[0]
        for old, new in changes.pop(name):
            if wire.count(old) != 1:
                raise ValueError(f"Ambiguous routed segment on {name}")
            wire = wire.replace(old, new)
        return wire

    routed = NET.sub(rewrite, nets)
    if changes:
        raise ValueError(f"Missing DEF nets: {', '.join(changes)}")
    return design[:start] + routed + design[end:], rows


def write_jumps(path, rows):
    with path.open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            (
                "net",
                "receiver",
                "layer",
                "prior_multiple",
                "x1_dbu",
                "y1_dbu",
                "x2_dbu",
                "y2_dbu",
            )
        )
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "route", type=Path, help="Directory containing ram.def and antenna.rpt"
    )
    parser.add_argument("outdir", type=Path, help="Separate candidate output directory")
    parser.add_argument("--multiple", type=Decimal, default=Decimal(2))
    parser.add_argument(
        "--max-layer",
        choices=tuple(WIDTH),
        default="met4",
        help="Highest signal layer available for a jumper",
    )
    parser.add_argument(
        "--nearest-segment",
        action="store_true",
        help="Prefer the wire segment nearest the receiver before choosing a legal via site",
    )
    parser.add_argument(
        "--all-segments",
        action="store_true",
        help="Try a jumper on each eligible segment of the receiver's failing layer",
    )
    parser.add_argument(
        "--span",
        type=int,
        choices=(1, 2),
        default=2,
        help="Upper-metal track pitches between vias",
    )
    args = parser.parse_args()
    if not args.multiple.is_finite() or args.multiple < 1:
        parser.error("--multiple must be finite and at least 1")
    if args.route.resolve() == args.outdir.resolve():
        parser.error("Choose a separate output directory")
    design = (args.route / "ram.def").read_text()
    failures = worst_receivers(args.route / "antenna.rpt", args.multiple)
    try:
        routed, rows = propose_jumpers(
            design,
            failures,
            args.max_layer,
            span=args.span,
            nearest_segment=args.nearest_segment,
            all_segments=args.all_segments,
        )
    except ValueError as error:
        parser.error(str(error))
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "ram.def").write_text(routed)
    write_jumps(args.outdir / "jumps.csv", rows)
    print(
        f"Placed {len(rows)} candidate jumps for {len(failures)} nets above {args.multiple}×."
    )


if __name__ == "__main__":
    main()
