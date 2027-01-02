# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo
# Copyright ©2023 Efabless Corporation
import os
import re
from decimal import Decimal
from fnmatch import fnmatch
from pathlib import Path

import yaml
from librelane.common import mkdirp
from librelane.flows import Flow


class BuildError(ValueError):
    def __init__(self, message, exit_code=os.EX_USAGE):
        super().__init__(message)
        self.exit_code = exit_code


def build_ram(
    size="32x32",
    *,
    pdk="sky130A",
    scl=None,
    pdk_root=None,
    building_blocks="ram",
    variant=None,
    latch=True,
    horizontal_halo=Decimal("2.5"),
    vertical_halo=Decimal("2.5"),
    default_clock_period=Decimal(20),
    min_height=Decimal(0),
    min_core_height=Decimal(0),
    pin_placement=None,
    pack_control_columns=False,
    balance_mux_rows=False,
    word_rows=None,
    compact_read_drivers=False,
    ram8_slew_repair=False,
    ram512_timing_repair=None,
    ram32x64_slew_repair=None,
    banked_dual_read=False,
    local_dual_read=False,
    receiver_diode_map=None,
    antenna_feedback=None,
    propose_jumpers=False,
    flow_name="DFFRAMFlow",
    config_override_strings=(),
    frm=None,
    to=None,
    skip=(),
    tag=None,
    last_run=False,
    with_initial_state=None,
    output_dir=".",
):
    """Build one macro, write build/ and products/ under output_dir, and return its LibreLane State."""
    root = Path(__file__).resolve().parent.parent
    pdk_root = pdk_root or os.environ.get("PDK_ROOT")
    if antenna_feedback is not None:
        antenna_feedback = Decimal(str(antenna_feedback))
    if variant == "DEFAULT":
        variant = None

    if pdk == "ihp-sg13g2":
        from librelane import __version__

        if int(__version__.split(".")[0]) < 3:
            raise BuildError(
                "Use LibreLane 3.0.17 with its pinned IHP SG13G2 PDK.", os.EX_CONFIG
            )
        if building_blocks != "ram":
            raise BuildError(
                "The IHP SG13G2 port currently maps the RAM building blocks."
            )
        scl = scl or "sg13g2_stdcell"
    else:
        scl = scl or "sky130_fd_sc_hd"
    platform = f"{pdk}:{scl}"

    bb_dir = os.path.join(root, "models", building_blocks)
    if not os.path.isdir(bb_dir):
        raise BuildError(
            f"Generic building blocks {building_blocks} not found.", os.EX_NOINPUT
        )

    pdk_dir = os.path.join(root, "platforms", pdk, scl)
    if not os.path.isdir(pdk_dir):
        raise BuildError(
            f"Definitions for platform {platform} not found.", os.EX_NOINPUT
        )

    block_definitions_used = os.path.join(pdk_dir, "block_definitions.v")
    bb_used = os.path.join(bb_dir, "model.v")
    platform_config_file = os.path.join(bb_dir, "config.yml")
    platform_config = yaml.safe_load(open(platform_config_file))

    m = re.fullmatch(r"(\d+)x(\d+)", size)
    if m is None:
        raise BuildError(f"Invalid RAM size '{size}'.")

    words = int(m[1])
    word_width = int(m[2])
    word_width_bytes = word_width // 8

    sky130_hd_ram = (
        pdk in ("sky130A", "sky130B")
        and scl == "sky130_fd_sc_hd"
        and building_blocks == "ram"
    )
    dual32x64 = (
        sky130_hd_ram
        and (words, word_width) == (32, 64)
        and variant == "1RW1R"
        and latch
    )
    single512x64 = (
        sky130_hd_ram and (words, word_width) == (512, 64) and variant is None
    )
    default_layout = not any(
        (
            word_rows,
            pack_control_columns,
            balance_mux_rows,
            banked_dual_read,
            local_dual_read,
            compact_read_drivers,
        )
    )
    if ram32x64_slew_repair is None:
        ram32x64_slew_repair = dual32x64 and default_layout
    if ram512_timing_repair is None:
        ram512_timing_repair = single512x64 and default_layout

    pin_placement = pin_placement or (
        "wirelength" if ram32x64_slew_repair or local_dual_read else "ordered"
    )
    pin_order_file = (
        os.path.join(bb_dir, "pin_order.cfg") if pin_placement == "ordered" else None
    )

    if ram32x64_slew_repair:
        if not dual32x64:
            raise BuildError(
                "--ram32x64-slew-repair requires a SKY130 HD 32x64 1RW1R latch RAM."
            )
        if (
            banked_dual_read
            or compact_read_drivers
            or word_rows not in (None, "folded")
        ):
            raise BuildError(
                "The 32x64 repair uses its own read circuit and folded placement."
            )
        word_rows = "folded"

    if ram512_timing_repair:
        if not single512x64:
            raise BuildError(
                "--ram512-timing-repair requires a SKY130 HD 512x64 1RW RAM."
            )
        word_rows = word_rows or "columns"

    if ram8_slew_repair and (
        pdk not in ("sky130A", "sky130B")
        or scl != "sky130_fd_sc_hd"
        or building_blocks != "ram"
        or variant is not None
        or (words, word_width) != (8, 32)
    ):
        raise BuildError("--ram8-slew-repair requires a SKY130 HD 8x32 1RW RAM.")

    if local_dual_read:
        if not (
            sky130_hd_ram
            and variant == "1RW1R"
            and words in (128, 256)
            and word_width == 32
            and latch
        ):
            raise BuildError(
                "--local-dual-read requires a SKY130 HD 128x32 or 256x32 1RW1R latch RAM."
            )
        if word_rows or banked_dual_read or compact_read_drivers:
            raise BuildError("--local-dual-read selects its own circuit and placement.")
        word_rows = "local"

    if banked_dual_read:
        if variant != "1RW1R":
            raise BuildError("--banked-dual-read requires the 1RW1R RAM variant.")
        compact_read_drivers = True
        word_rows = word_rows or "columns"

    if propose_jumpers and antenna_feedback is None:
        raise BuildError("--propose-jumpers requires --antenna-feedback MULTIPLE.")
    if antenna_feedback is not None and (
        not antenna_feedback.is_finite() or antenna_feedback < 1
    ):
        raise BuildError("--antenna-feedback requires a finite multiple of at least 1.")

    if (receiver_diode_map or antenna_feedback is not None) and not (
        local_dual_read
        or (banked_dual_read and word_rows == "columns")
        or (
            variant is None
            and building_blocks == "ram"
            and pdk in ("sky130A", "sky130B")
            and scl == "sky130_fd_sc_hd"
            and word_rows in ("byte", "paired", "columns")
        )
    ):
        raise BuildError(
            "Receiver diodes require SKY130 HD 1RW byte, paired or column placement, --local-dual-read, or --banked-dual-read with column placement."
        )

    if word_rows and (building_blocks != "ram" or variant not in (None, "1RW1R")):
        raise BuildError("--word-rows requires a 1RW or 1RW1R RAM.")
    if word_rows and (pack_control_columns or balance_mux_rows):
        raise BuildError(
            "--word-rows has its own control and mux placement. Choose one placement strategy."
        )

    if compact_read_drivers and (
        pdk not in ("sky130A", "sky130B")
        or scl != "sky130_fd_sc_hd"
        or building_blocks != "ram"
        or variant not in (None, "1RW1R")
        or words < 32
    ):
        raise BuildError(
            "--compact-read-drivers requires a 1RW or 1RW1R SKY130 HD RAM of at least 32 words."
        )

    if os.getenv("FORCE_ACCEPT_SIZE") != 1:
        if (
            words not in platform_config["counts"]
            or word_width not in platform_config["widths"]
        ):
            raise BuildError("Size %s not supported by %s." % (size, building_blocks))

        if variant not in platform_config["variants"]:
            raise BuildError(
                "Variant %s is unsupported by %s." % (variant, building_blocks)
            )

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
        output_dir, "build", f"{pdk}-{scl}-{'latch' if latch else 'dff'}", design
    )
    mkdirp(build_dir)

    tech_info_path = os.path.join(root, "platforms", pdk, scl, "tech.yml")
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
    if (
        platform == "ihp-sg13g2:sg13g2_stdcell"
        and default_layout
        and latch
        and (words, word_width) == (256, 32)
        and variant == "1RW1R"
    ):
        synth_defines.append("DFFRAM_IHP_BANK_CONTROL_DIODES")
    if ram32x64_slew_repair:
        synth_defines.append("DFFRAM_RAM32X64_LOCAL_READ")
    if ram512_timing_repair and latch:
        synth_defines.append("DFFRAM_RAM512_DELAY_DATA")
    if ram8_slew_repair:
        synth_defines.append("DFFRAM_RAM8_SLEW_REPAIR")
    if compact_read_drivers:
        synth_defines.append("DFFRAM_COMPACT_READ")
    if banked_dual_read:
        synth_defines.append("DFFRAM_BANKED_DUAL_READ")
    if local_dual_read:
        synth_defines.append("DFFRAM_LOCAL_DUAL_READ")

    TargetFlow = Flow.factory.get(flow_name) or Flow.factory.get("DFFRAMFlow")
    dffram_flow = TargetFlow(
        {
            "DESIGN_NAME": design,
            "CLOCK_PORT": "CLK",
            "CLOCK_PERIOD": clock_period,
            "GPL_CELL_PADDING": 0,
            "DPL_CELL_PADDING": 0,
            "RT_MAX_LAYER": rt_max_layer,
            # The local trees use the full routing capacity below the parent layer.
            **(
                {"GRT_ADJUSTMENT": 0, "DFFRAM_REPAIR_LOCAL_READ": True}
                if local_dual_read
                else {}
            ),
            "GRT_ALLOW_CONGESTION": True,
            "PDK": pdk,
            "STD_CELL_LIBRARY": scl,
            "RAM_SIZE": size,
            "BUILDING_BLOCKS": building_blocks,
            "PACK_CONTROL_COLUMNS": pack_control_columns,
            "BALANCE_MUX_ROWS": balance_mux_rows,
            "DFFRAM_STRONG_OUTPUT_MUX": ram512_timing_repair and not latch,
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
                *(
                    [os.path.join(pdk_dir, "local_dual_read.v")]
                    if local_dual_read
                    else []
                ),
                *(
                    [os.path.join(pdk_dir, "ram16_local_read.v")]
                    if ram32x64_slew_repair
                    else []
                ),
            ],
            "SYNTH_ELABORATE_ONLY": True,
            "SYNTH_ELABORATE_FLATTEN": True,
            "SYNTH_PARAMETERS": [f"WSIZE={logical_width}", f"USE_LATCH={int(latch)}"],
            "GRT_REPAIR_ANTENNAS": False,
            # Post-route jumpers preserve the fully occupied SG13G2 placement rows.
            **({"DRT_ANTENNA_REPAIR_JUMPER_ONLY": True} if pdk == "ihp-sg13g2" else {}),
            "MINIMUM_HEIGHT": min_height,
            "MINIMUM_CORE_HEIGHT": min_core_height,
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

    mkdirp(os.path.join(output_dir, "products"))
    final_state.save_snapshot(
        os.path.join(
            output_dir,
            "products",
            design,
        )
    )
    return final_state
