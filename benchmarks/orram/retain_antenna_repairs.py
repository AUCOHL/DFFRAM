#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Keep wire repairs that improved a net's independently measured antenna result."""

import argparse
import csv
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from antenna_jumpers import NET
from antenna_report import checked_violations


def load_route(path):
    if (path / "independent.drc").stat().st_size or not re.search(
        r"^DESIGN_IS_ROUTED 1$", (path / "independent.log").read_text(), re.MULTILINE
    ):
        raise ValueError(
            f"{path} must pass the independent connectivity and routing DRC checks"
        )
    rules = defaultdict(list)
    for rule in checked_violations(path):
        rules[rule.net].append(rule)
    scores = {
        net: (max(r.multiple for r in rows), len({r.pin for r in rows}), len(rows))
        for net, rows in rules.items()
    }
    design = (path / "ram.def").read_text()
    start = design.index("\nNETS ")
    end = design.index("\nEND NETS", start)
    section = design[start:end]
    nets = {match[1]: match[0] for match in NET.finditer(section)}
    if len(nets) != int(section.split()[1]) or not scores.keys() <= nets.keys():
        raise ValueError(f"Unrecognized DEF or antenna net names in {path}")
    return design[:start], section, design[end:], nets, scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("outdir", type=Path)
    parser.add_argument(
        "trials",
        type=Path,
        nargs="+",
        help="Checked layouts with the same placement and connectivity",
    )
    args = parser.parse_args()
    if args.outdir.resolve() in {p.resolve() for p in (args.base, *args.trials)}:
        parser.error("Choose a separate output directory")
    prefix, section, suffix, original, scores = load_route(args.base)
    best = dict(scores)
    accepted = {}
    passing = (Decimal(0), 0, 0)
    for path in args.trials:
        head, _, tail, nets, trial_scores = load_route(path)
        if head != prefix or tail != suffix or nets.keys() != original.keys():
            parser.error(f"{path} differs in placement, pins, supplies or net names")
        for net, wire in nets.items():
            if wire == original[net]:
                continue
            if wire.partition("+ ROUTED")[0] != original[net].partition("+ ROUTED")[0]:
                parser.error(
                    f"The connections or net properties changed on {net} in {path}"
                )
            score = trial_scores.get(net, passing)
            if score < best.get(net, passing):
                best[net] = score
                accepted[net] = (path.name, wire)

    def replace(match):
        return accepted[match[1]][1] if match[1] in accepted else match[0]

    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "ram.def").write_text(prefix + NET.sub(replace, section) + suffix)
    with (args.outdir / "selected.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            (
                "net",
                "trial",
                "prior_worst_failing_multiple",
                "selected_worst_failing_multiple",
            )
        )
        for net, (trial, _) in sorted(accepted.items()):
            writer.writerow((net, trial, scores[net][0], best[net][0] or ""))
    print(
        f"Kept improved wire geometry on {len(accepted)} nets. Reopen and audit the combined layout."
    )


if __name__ == "__main__":
    main()
