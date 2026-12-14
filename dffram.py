#!/usr/bin/env python3
# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo
# Copyright ©2023 Efabless Corporation
import os
import re
from fnmatch import fnmatch
from decimal import Decimal

import yaml
import cloup
from librelane.common import mkdirp
from librelane.logging import err
from librelane.flows import cloup_flow_opts, Flow

import librelane_plugin_dffram  # noqa: F401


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
@cloup.option("--latch/--dff", default=True, help="Whether to use latches or dffs")
@cloup.option(
    "--pin-placement",
    type=cloup.Choice(["ordered", "wirelength"]),
    default="ordered",
    show_default=True,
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
    "--ram8-slew-repair",
    is_flag=True,
    help="Use stronger read and select drivers for a standalone SKY130 HD 8x32 1RW RAM.",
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
def main(
    pdk,
    scl,
    frm,
    to,
    skip,
    tag,
    last_run,
    with_initial_state,
    size,
    building_blocks,
    variant,
    horizontal_halo,
    vertical_halo,
    default_clock_period,
    min_height,
    flow_name,
    pdk_root,
    config_override_strings,
    latch,
    pin_placement,
    pack_control_columns,
    balance_mux_rows,
    word_rows,
    compact_read_drivers,
    ram8_slew_repair,
    banked_dual_read,
    receiver_diode_map,
    antenna_feedback,
    propose_jumpers,
    **kwargs,
):
    if variant == "DEFAULT":
        variant = None

    if pdk == "ihp-sg13g2":
        from librelane import __version__

        if int(__version__.split(".")[0]) < 3:
            err("Use LibreLane 3.0.17 with its pinned IHP SG13G2 PDK.")
            exit(os.EX_CONFIG)
        if building_blocks != "ram":
            err("The IHP SG13G2 port currently maps the RAM building blocks.")
            exit(os.EX_USAGE)
        scl = scl or "sg13g2_stdcell"
    else:
        scl = scl or "sky130_fd_sc_hd"
    platform = f"{pdk}:{scl}"

    bb_dir = os.path.join(".", "models", building_blocks)
    if not os.path.isdir(bb_dir):
        err(f"Generic building blocks {building_blocks} not found.")
        exit(os.EX_NOINPUT)

    pdk_dir = os.path.join(".", "platforms", pdk, scl)
    if not os.path.isdir(pdk_dir):
        err(f"Definitions for platform {platform} not found.")
        exit(os.EX_NOINPUT)

    block_definitions_used = os.path.join(pdk_dir, "block_definitions.v")
    bb_used = os.path.join(bb_dir, "model.v")
    platform_config_file = os.path.join(bb_dir, "config.yml")
    platform_config = yaml.safe_load(open(platform_config_file))

    pin_order_file = (
        os.path.join(bb_dir, "pin_order.cfg") if pin_placement == "ordered" else None
    )
    m = re.match(r"(\d+)x(\d+)", size)
    if m is None:
        err(f"Invalid RAM size '{size}'.")
        exit(os.EX_USAGE)

    words = int(m[1])
    word_width = int(m[2])
    word_width_bytes = word_width // 8

    if ram8_slew_repair and (
        pdk not in ("sky130A", "sky130B")
        or scl != "sky130_fd_sc_hd"
        or building_blocks != "ram"
        or variant is not None
        or (words, word_width) != (8, 32)
    ):
        err("--ram8-slew-repair requires a SKY130 HD 8x32 1RW RAM.")
        exit(os.EX_USAGE)

    if banked_dual_read:
        if variant != "1RW1R":
            err("--banked-dual-read requires the 1RW1R RAM variant.")
            exit(os.EX_USAGE)
        compact_read_drivers = True
        word_rows = word_rows or "columns"

    if propose_jumpers and antenna_feedback is None:
        err("--propose-jumpers requires --antenna-feedback MULTIPLE.")
        exit(os.EX_USAGE)
    if antenna_feedback is not None and (
        not antenna_feedback.is_finite() or antenna_feedback < 1
    ):
        err("--antenna-feedback requires a finite multiple of at least 1.")
        exit(os.EX_USAGE)

    if (receiver_diode_map or antenna_feedback is not None) and not (
        (banked_dual_read and word_rows == "columns")
        or (
            variant is None
            and building_blocks == "ram"
            and pdk in ("sky130A", "sky130B")
            and scl == "sky130_fd_sc_hd"
            and word_rows in ("byte", "paired", "columns")
        )
    ):
        err(
            "Receiver diodes require SKY130 HD 1RW byte, paired or column placement, or --banked-dual-read with column placement."
        )
        exit(os.EX_USAGE)

    if word_rows and (building_blocks != "ram" or variant not in (None, "1RW1R")):
        err("--word-rows requires a 1RW or 1RW1R RAM.")
        exit(os.EX_USAGE)
    if word_rows and (pack_control_columns or balance_mux_rows):
        err(
            "--word-rows has its own control and mux placement. Choose one placement strategy."
        )
        exit(os.EX_USAGE)

    if compact_read_drivers and (
        pdk not in ("sky130A", "sky130B")
        or scl != "sky130_fd_sc_hd"
        or building_blocks != "ram"
        or variant not in (None, "1RW1R")
        or words < 32
    ):
        err(
            "--compact-read-drivers requires a 1RW or 1RW1R SKY130 HD RAM of at least 32 words."
        )
        exit(os.EX_USAGE)

    if os.getenv("FORCE_ACCEPT_SIZE") != 1:
        if (
            words not in platform_config["counts"]
            or word_width not in platform_config["widths"]
        ):
            err("Size %s not supported by %s." % (size, building_blocks))
            exit(os.EX_USAGE)

        if variant not in platform_config["variants"]:
            err("Variant %s is unsupported by %s." % (variant, building_blocks))
            exit(os.EX_USAGE)

    variant_string = ("_%s" % variant) if variant is not None else ""
    design_name_template = platform_config["design_name_template"]
    design = os.getenv("FORCE_DESIGN_NAME") or design_name_template.format(
        **{
            "count": words,
            "width": word_width,
            "width_bytes": word_width_bytes,
            "variant": variant_string,
        }
    )

    build_dir = os.path.join(
        "build", f"{pdk}-{scl}-{'latch' if latch else 'dff'}", design
    )
    mkdirp(build_dir)

    tech_info_path = os.path.join(".", "platforms", pdk, scl, "tech.yml")
    tech_info = yaml.safe_load(open(tech_info_path))

    clock_period = default_clock_period
    block_clock_periods = tech_info["sta"]["clock_periods"].get(building_blocks)
    if block_clock_periods is not None:
        for wildcard, period in block_clock_periods.items():
            if fnmatch(size, wildcard):
                clock_period = period
                break

    logical_width = word_width_bytes
    if building_blocks == "rf":
        logical_width = word_width

    rt_max_layer = tech_info["metal_layers"]["rt-max-layer"]
    synth_defines = []
    if ram8_slew_repair:
        synth_defines.append("DFFRAM_RAM8_SLEW_REPAIR")
    if compact_read_drivers:
        synth_defines.append("DFFRAM_COMPACT_READ")
    if banked_dual_read:
        synth_defines.append("DFFRAM_BANKED_DUAL_READ")

    TargetFlow = Flow.factory.get(flow_name) or Flow.factory.get("DFFRAMFlow")
    dffram_flow = TargetFlow(
        {
            "DESIGN_NAME": design,
            "CLOCK_PORT": "CLK",
            "CLOCK_PERIOD": clock_period,
            "GPL_CELL_PADDING": 0,
            "DPL_CELL_PADDING": 0,
            "RT_MAX_LAYER": rt_max_layer,
            "GRT_ALLOW_CONGESTION": True,
            "PDK": pdk,
            "STD_CELL_LIBRARY": scl,
            "RAM_SIZE": size,
            "BUILDING_BLOCKS": building_blocks,
            "PACK_CONTROL_COLUMNS": pack_control_columns,
            "BALANCE_MUX_ROWS": balance_mux_rows,
            "WORD_ROW_LAYOUT": word_rows or "hierarchical",
            **(
                {"RECEIVER_DIODE_MAP": receiver_diode_map} if receiver_diode_map else {}
            ),
            **(
                {
                    "DFFRAM_ANTENNA_FEEDBACK": True,
                    "DFFRAM_ANTENNA_MULTIPLE": antenna_feedback,
                    "DFFRAM_PROPOSE_JUMPERS": propose_jumpers,
                }
                if antenna_feedback is not None
                else {}
            ),
            **({"VERILOG_DEFINES": synth_defines} if synth_defines else {}),
            "VERILOG_FILES": [
                block_definitions_used,
                bb_used,
            ],
            "SYNTH_ELABORATE_ONLY": True,
            "SYNTH_ELABORATE_FLATTEN": True,
            "SYNTH_PARAMETERS": [f"WSIZE={logical_width}", f"USE_LATCH={int(latch)}"],
            "GRT_REPAIR_ANTENNAS": False,
            # PlaceRAM already fills every site. Post-route jumpers preserve this placement.
            **({"DRT_ANTENNA_REPAIR_JUMPER_ONLY": True} if pdk == "ihp-sg13g2" else {}),
            "MINIMUM_HEIGHT": min_height,
            "VERTICAL_HALO": vertical_halo,
            "HORIZONTAL_HALO": horizontal_halo,
            "CLOCK_PERIOD": clock_period,
            # IO Placement
            "FP_PIN_ORDER_CFG": pin_order_file,
            "FP_IO_VTHICKNESS_MULT": Decimal(2),
            "FP_IO_HTHICKNESS_MULT": Decimal(2),
            "FP_IO_HEXTEND": Decimal(0),
            "FP_IO_VEXTEND": Decimal(0),
            "FP_IO_VLENGTH": 2,
            "FP_IO_HLENGTH": 2,
            # PDN
            "FP_PDN_MULTILAYER": False,
        },
        design_dir=os.path.abspath(build_dir),
        pdk_root=pdk_root,
        config_override_strings=config_override_strings,
    )

    final_state = dffram_flow.start(
        frm=frm,
        to=to,
        skip=skip,
        tag=tag,
        last_run=last_run,
        with_initial_state=with_initial_state,
    )

    mkdirp("products")
    final_state.save_snapshot(
        os.path.join(
            "products",
            design,
        )
    )


if __name__ == "__main__":
    main()
