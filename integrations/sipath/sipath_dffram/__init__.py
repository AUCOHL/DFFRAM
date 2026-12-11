# SPDX-License-Identifier: Apache-2.0
"""Measure the actual capacity and footprint of a routed DFFRAM child."""

import re

from sipath import registry


@registry.score
def dffram_bit_density(metrics):
    return metrics.get("dffram_bits_per_mm2")


@registry.step(
    "dffram_density", requires={"routed"}, provides=(), score="dffram_bit_density"
)
def dffram_density(ctx):
    """Count single-port storage bits and read the die outline from OpenDB."""
    top = re.fullmatch(r"RAM([1-9]\d*)", ctx.design.top)
    if top is None:
        raise ValueError("dffram_density expects a single-port DFFRAM child")
    counts = ctx.session.value(r"""
        set block [ord::get_db_block]
        set stored 0
        foreach inst [$block getInsts] {
            if {[string match *.STORAGE [$inst getName]]} {incr stored}
        }
        set bits 0
        foreach term [$block getBTerms] {
            if {[regexp {^Di0\[[0-9]+\]$} [$term getName]]} {incr bits}
        }
        set box [$block getDieArea]
        list $stored $bits [ord::dbu_to_microns [$box dx]] [ord::dbu_to_microns [$box dy]]
        """)
    storage_count, width, die_w, die_h = counts.split()
    words, bits, stored = int(top[1]), int(width), int(storage_count)
    w, h = float(die_w), float(die_h)
    if not bits or stored != words * bits or min(w, h) <= 0:
        raise ValueError(
            f"{ctx.design.top}: {stored} storage cells, expected {words} × {bits}, die {w} × {h} µm"
        )
    ctx.metrics.update(
        dffram_words=words,
        dffram_word_bits=bits,
        dffram_storage_bits=stored,
        dffram_die_width_um=w,
        dffram_die_height_um=h,
        dffram_bits_per_mm2=stored * 1_000_000 / (w * h),
    )
