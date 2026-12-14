#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Count foundry antenna violations and check a separate measured/allowed ceiling."""

import argparse
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class AntennaRule:
    net: str
    pin: str
    layer: str
    measured: Decimal
    allowed: Decimal
    violated: bool

    @property
    def multiple(self):
        return self.measured / self.allowed


def antenna_rules(report, include_passing=False):
    net = pin = layer = measured = None
    with report.open() as rows:
        for line in rows:
            value = line.strip()
            if value.startswith("Net:"):
                net, pin, layer, measured = value[4:].strip(), None, None, None
            elif value.startswith("Pin:"):
                pin, layer, measured = value.split()[1], None, None
            elif value.startswith("Layer:"):
                layer, measured = value.split()[1], None
            elif value.startswith(("Partial area ratio:", "Cumulative area ratio:")):
                measured = Decimal(value.split()[-1])
            elif value.startswith("Required ratio:"):
                flagged = "(VIOLATED)" in value
                if flagged or include_passing:
                    allowed = Decimal(value.split()[2])
                    if None in (net, pin, layer, measured) or (
                        flagged and allowed <= 0
                    ):
                        raise ValueError(
                            f"Incomplete antenna rule in {report}: {value}"
                        )
                    if allowed > 0:
                        yield AntennaRule(net, pin, layer, measured, allowed, flagged)
                measured = None
            elif "(VIOLATED)" in value:
                raise ValueError(f"Unrecognized flagged rule in {report}: {value}")


def counts(rows):
    return len({r.net for r in rows}), len({r.pin for r in rows})


def checked_violations(route):
    rules = list(antenna_rules(route / "antenna.rpt"))
    log = (route / "independent.log").read_text()
    for count, kind in zip(counts(rules), ("net", "pin")):
        if not re.search(rf"Found {count} {kind} violations?\.", log):
            raise ValueError(
                f"{route}: the antenna report disagrees with the OpenROAD {kind} count"
            )
    return rules


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "route",
        type=Path,
        help="Directory with antenna.rpt and independent.log from check_dual_route.tcl",
    )
    parser.add_argument("--max-multiple", type=Decimal, required=True)
    parser.add_argument(
        "--verbose-report",
        type=Path,
        help="Full check_antennas -verbose report from the same reopened design, including passing receivers",
    )
    args = parser.parse_args()
    if not args.max_multiple.is_finite() or args.max_multiple < 1:
        parser.error("--max-multiple must be finite and at least 1")
    try:
        rules = checked_violations(args.route)
    except ValueError as error:
        parser.error(str(error))
    raw = counts(rules)
    above = [r for r in rules if r.measured > args.max_multiple * r.allowed]
    nets, pins = counts(above)
    print(f"PDK violations: {raw[0]} nets, {raw[1]} pins")
    print(f"Above {args.max_multiple}×: {nets} nets, {pins} pins")
    peak = max(rules, key=lambda r: r.multiple, default=None)
    if args.verbose_report:
        full_peak = None
        flagged = set()
        for rule in antenna_rules(args.verbose_report, include_passing=True):
            if full_peak is None or rule.multiple > full_peak.multiple:
                full_peak = rule
            if rule.violated:
                flagged.add(rule)
        if full_peak is None or flagged != set(rules):
            parser.error(
                "The full report is empty or disagrees with the ordinary antenna report"
            )
        peak = full_peak
    if peak:
        print(
            f"Worst: {peak.multiple}× ({peak.measured}/{peak.allowed}) on {peak.net}, {peak.pin}, {peak.layer}"
        )
    return bool(above)


if __name__ == "__main__":
    raise SystemExit(main())
