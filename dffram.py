#!/usr/bin/env python3
# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo
# Copyright ©2023 Efabless Corporation
from decimal import Decimal

import cloup
from librelane.flows import cloup_flow_opts
from librelane.logging import err

from librelane_plugin_dffram.compiler import BuildError, build_ram


@cloup.command()
@cloup.option("-b", "--building-blocks", default="ram")
@cloup.option(
    "-v", "--variant", default=None, help="Use design variants (such as 1RW1R)"
)
@cloup.option(
    "-C",
    "--clock-period",
    "default_clock_period",
    default=20,
    type=Decimal,
    help="Fallback clock period for STA (when unspecified by the platform)",
)
@cloup.option(
    "--horizontal-halo",
    default=2.5,
    type=Decimal,
    help="Horizontal halo in µm",
)
@cloup.option(
    "--vertical-halo",
    default=2.5,
    type=Decimal,
    help="Vertical halo in µm",
)
@cloup.option(
    "-H",
    "--min-height",
    default=0.0,
    type=Decimal,
    help="Minimum height in µm",
)
@cloup.option(
    "--min-core-height",
    default=0,
    type=Decimal,
    help="Minimum core height in µm for power straps that must reach a parent grid.",
)
@cloup.option("--latch/--dff", default=True, help="Whether to use latches or dffs")
@cloup.option(
    "--pin-placement",
    type=cloup.Choice(["ordered", "wirelength"]),
    default=None,
    help="Use the model's pin order or let OpenROAD match boundary pins to the placed cells.",
)
@cloup.option(
    "--pack-control-columns",
    is_flag=True,
    help="Distribute right-side RAM control cells across occupied rows (experimental).",
)
@cloup.option(
    "--balance-mux-rows",
    is_flag=True,
    help="Distribute output muxes and their input diodes across two rows (experimental).",
)
@cloup.option(
    "--word-rows",
    type=cloup.Choice(["edge", "byte", "paired", "columns"]),
    help="Place one or two words per row with bank-local controls (experimental).",
)
@cloup.option(
    "--compact-read-drivers",
    is_flag=True,
    help="Share write-data inversion across each bank's SKY130 HD read drivers (experimental).",
)
@cloup.option(
    "--ram32x64-slew-repair/--no-ram32x64-slew-repair",
    default=None,
    help="Split the eight-word read buses and fold the SKY130 HD 32x64 1RW1R latch array.",
)
@cloup.option(
    "--ram512-timing-repair/--no-ram512-timing-repair",
    default=None,
    help="Use the SKY130 HD 512x64 1RW timing repair for the selected storage type.",
)
@cloup.option(
    "--ram8-slew-repair",
    is_flag=True,
    help="Use stronger read and select drivers for a standalone SKY130 HD 8x32 1RW RAM.",
)
@cloup.option(
    "--local-dual-read",
    is_flag=True,
    help="Use local read trees and automatic post-route repairs for SKY130 HD 128x32 and 256x32 1RW1R.",
)
@cloup.option(
    "--banked-dual-read",
    is_flag=True,
    help="Share read registers across 32 words and gate inactive write paths (experimental SKY130 HD 1RW1R).",
)
@cloup.option(
    "--receiver-diode-map",
    type=cloup.Path(exists=True, dir_okay=False, resolve_path=True),
    help="Place protection diodes beside bank control pins listed in a net,pin CSV.",
)
@cloup.option(
    "--antenna-feedback",
    type=Decimal,
    metavar="MULTIPLE",
    help="Audit the detailed route and write a receiver-diode map for pins above this measured/allowed ratio.",
)
@cloup.option(
    "--propose-jumpers",
    is_flag=True,
    help="With --antenna-feedback, generate a separate SKY130 HD jumper candidate up to RT_MAX_LAYER.",
)
@cloup_flow_opts(accept_config_files=False)
@cloup.argument("size", default="32x32", nargs=1)
def main(design_dir=None, pad=None, **options):
    # LibreLane 3 also resolves a pad library. DFFRAM builds core macros.
    try:
        return build_ram(output_dir=design_dir or ".", **options)
    except BuildError as error:
        err(str(error))
        raise SystemExit(error.exit_code) from error


if __name__ == "__main__":
    main()
