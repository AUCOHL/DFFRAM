#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a measured local-read route against the registered ORRAM reference."""

import argparse
import csv
import re
import sys
from decimal import Decimal
from itertools import product
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
PVT = ("ff_n40C_1v95", "tt_025C_1v80", "ss_100C_1v60")
RC = ("min", "nom", "max")


def require(pattern, log):
    match = re.search(pattern, log.read_text(), re.MULTILINE)
    if not match:
        raise ValueError(f"Missing {pattern} in {log}")
    return match.groups()


def reference(table, words):
    with (BENCH / table).open() as source:
        return [
            row
            for row in csv.DictReader(source)
            if row["layout"] == "ORRAM registered" and row["words"] == str(words)
        ]


def compare(words, route):
    """Use the common SDC for PPA and the compiler SDC for electrical closure."""
    measured = route / "measured"
    require(f"RAM{words}x32 1RW1R passed on both ports", measured / "directed.log")
    require(
        "Passed 512 measured cycles, 128 writes, 896 reads", measured / "simulation.log"
    )
    require(r"^DESIGN_IS_ROUTED 1$", route / "independent.log")
    for kind in ("net", "pin"):
        require(f"Found 0 {kind} violations\\.", route / "independent.log")
    if (route / "independent.drc").stat().st_size:
        raise ValueError("Non-empty independent DRC report")

    width, height = require(r"^DIE (\S+) (\S+)$", route / "independent.log")
    area = Decimal(width) * Decimal(height)
    [baseline] = reference("receiver-diodes.csv", words)
    reference_area = Decimal(baseline["area_um2"])
    reference_ppa = {
        (row["pvt"], row["rc"]): row for row in reference("receiver-power.csv", words)
    }
    for pvt, rc in product(PVT, RC):
        log = measured / f"{pvt}-{rc}.log"
        producer = measured / f"producer-{log.name}"
        for report in (log, producer):
            require(r"^Found 0 unannotated drivers\.", report)
            require(r"^Found 0 partially unannotated drivers\.", report)
        require(r"^Annotated [1-9]\d* pin activities\.$", log)
        require(r"^unannotated\s+0$", log)
        period, sweep_setup, sweep_hold = require(
            r"^SETUP_PERIOD ns=(\S+) setup_ns=(\S+) hold_ns=(\S+)", log
        )
        (power,) = require(r"^Total\s+\S+\s+\S+\s+\S+\s+(\S+)\s+", log)
        setup, hold = require(r"^SLACK setup_ns=(\S+) hold_ns=(\S+)", producer)
        slew, cap, fanout = require(
            r"^ELECTRICAL slew=(\d+) capacitance=(\d+) fanout=(\d+)", producer
        )
        ref = reference_ppa[pvt, rc]
        period = Decimal(period)
        power = Decimal(power) * 1000
        ref_period = Decimal(ref["setup_limited_period_ns"])
        ref_power = Decimal(ref["total_mw"])
        yield {
            "words": words,
            "pvt": pvt,
            "rc": rc,
            "area_um2": area,
            "orram_area_um2": reference_area,
            "setup_period_ns": period,
            "orram_setup_period_ns": ref_period,
            "workload_mw": power,
            "orram_workload_mw": ref_power,
            "producer_setup_ns": setup,
            "producer_hold_ns": hold,
            "slew": slew,
            "capacitance": cap,
            "fanout": fanout,
            "timing_and_drv_pass": min(
                map(Decimal, (setup, hold, sweep_setup, sweep_hold))
            )
            >= 0
            and not any(map(int, (slew, cap, fanout))),
            "ppa_win": area < reference_area
            and 0 < period < ref_period
            and 0 < power < ref_power,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", type=int, choices=(128, 256))
    parser.add_argument("route", type=Path)
    args = parser.parse_args()
    rows = list(compare(args.words, args.route))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return int(not all(r["timing_and_drv_pass"] and r["ppa_win"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())
