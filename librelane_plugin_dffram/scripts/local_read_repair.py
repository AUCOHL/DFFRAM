# SPDX-License-Identifier: Apache-2.0
"""Repair the routed SKY130 HD local read trees without moving any cells."""

import re
from decimal import Decimal

from .antenna_jumpers import (
    NET,
    RoutingShapes,
    rectangle,
    propose_jumpers,
    worst_receivers,
    write_jumps,
)
from .antenna_report import antenna_rules, counts
from .read_pair_routes import shapes


def check_timing(metrics, corners):
    """A wire fix must also pass the extracted timing and driver checks."""
    if not corners:
        raise ValueError("No configured timing corners for the repaired route")
    for corner in corners:
        for key in (
            "timing__setup_vio__count",
            "timing__hold_vio__count",
            "design__max_slew_violation__count",
            "design__max_cap_violation__count",
            "design__max_fanout_violation__count",
        ):
            count = metrics.get(f"{key}__corner:{corner}")
            if count != 0:
                raise ValueError(
                    f"Local read timing check {key} at {corner} returned {count!r}"
                )


def antenna_failures(report, metrics):
    """Use every flagged rule, even when OpenROAD rounds its ratio to 1."""
    actual = counts(list(antenna_rules(report)))
    native = tuple(metrics[f"antenna__violating__{key}"] for key in ("nets", "pins"))
    if actual != native or (not actual[0] and report.stat().st_size):
        raise ValueError(
            f"Invalid antenna report {report}: parsed {actual}, OpenROAD {native}"
        )
    return worst_receivers(report, Decimal(0))


def repair_antennas(design, failures, directory, max_layer, first_pass):
    # Break the long conductor near the receiver first. A split can expose
    # another branch of the same net in a later antenna check.
    routed, rows = propose_jumpers(
        design, failures, max_layer, span=1, bisect=not first_pass
    )
    write_jumps(directory / "jumps.csv", rows)
    missing = failures.keys() - {row[0] for row in rows}
    if missing:
        raise ValueError(
            f"No legal jumper at or below {max_layer} on {sorted(missing)}"
        )
    return routed, len(rows)


# A reopened DEF can expose narrow slivers where the 170 nm L1M1_PR_MR
# landing crosses the edge of a stepped li1 pin. Work relative to that
# contact on the 5 nm manufacturing grid, never at fixed macro coordinates.
CONTACT = re.compile(r"li1 \( (\d+) (\d+) \) L1M1_PR_MR\b")
MARKER = re.compile(
    r"violation type: (NS Metal|Metal Spacing)\s+srcs: net:(\S+)\s+"
    + r"bbox = \( *([\d.]+), *([\d.]+) *\) - \( *([\d.]+), *([\d.]+) *\) on Layer li1"
)


def contact_shift(wire, x, y, kind, box):
    x0, y0, x1, y1 = box
    # Reflect a flipped row back to the same pin orientation.
    sign = 1 if y0 + y1 <= 2 * y else -1
    lo, hi = sorted(((y0 - y) * sign, (y1 - y) * sign))
    edge = x0 - x, lo, x1 - x, hi
    if kind == "Metal Spacing" and edge == (-85, -95, 85, -85) and ".CG GATE )" in wire:
        return 0, -10 * sign
    if kind == "NS Metal":
        if edge == (-80, -86, 85, -84) and ".SEL1 X )" in wire:
            return 10, 0
        if edge == (5, -95, 85, 35) and ".READ Y )" in wire:
            return -85, 0
        if edge == (-45, -85, 85, -35) and ".CG GCLK )" in wire:
            # Keep the met1 landing away from the next track's via enclosure.
            if f"met1 ( {x + 460} {y} ) M1M2_" in wire:
                return 0, 50 * sign
            return 45, 0
    return None


def repair_contacts(design, report):
    """Only move an unambiguous contact on a recognized cell pin."""
    markers = {}
    for marker in report.read_text().strip().split("violation type: ")[1:]:
        match = MARKER.fullmatch("violation type: " + marker.strip())
        if not match or match[2] in markers:
            raise ValueError(
                f"Unsupported routing marker in {report}: {marker.strip()}"
            )
        markers[match[2]] = match[1], tuple(
            int(Decimal(value) * 1000) for value in match.groups()[2:]
        )
    total = len(markers)
    if not total:
        raise ValueError(f"Unrecognized DRC report {report}")

    start = design.index("\nNETS ")
    end = design.index("\nEND NETS", start)
    metal = RoutingShapes()
    for net in NET.finditer(design, start, end):
        for layer, bounds in shapes(net[0]):
            if layer == 1:
                metal.add(layer, bounds, net[1])

    def move(net):
        wire = net[0]
        if net[1] not in markers:
            return wire
        kind, box = markers.pop(net[1])
        candidates = []
        for contact in CONTACT.finditer(wire):
            x, y = map(int, contact.groups())
            shift = contact_shift(wire, x, y, kind, box)
            if shift:
                candidates.append((contact, x, y, shift))
        if len(candidates) != 1:
            raise ValueError(f"No unique li1 repair for {net[1]} in {report}")
        contact, x, y, (dx, dy) = candidates[0]
        if dx == -85:
            # A READ output pin allows a landing on either side of its step.
            # Reserve the 290 x 230 nm met1 enclosure plus 140 nm spacing.
            for dx in (-85, 95):
                p = x + dx, y
                if metal.clear(1, rectangle(p, p, 285, 255), net[1]):
                    break
            else:
                raise ValueError(f"Blocked READ contact on {net[1]}")
        landing = x + dx, y + dy
        metal.add(1, rectangle(landing, landing, 145, 115), net[1])
        point = f"( {x + dx} {y + dy} )"
        # Keep the original met1 endpoint, including any stacked via.
        return (
            wire[: contact.start()]
            + f"li1 {point} L1M1_PR_MR\n"
            + f"      NEW met1 {point} ( {x} {y} )"
            + wire[contact.end() :]
        )

    routed = NET.sub(move, design[start:end])
    if markers:
        raise ValueError(f"Missing nets for li1 repair: {sorted(markers)}")
    return design[:start] + routed + design[end:], total
