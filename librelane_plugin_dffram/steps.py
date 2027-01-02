# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo
# Copyright ©2023 Efabless Corporation
import os
import math
import sys
from pathlib import Path
from typing import List, Optional
from decimal import Decimal

import yaml
from librelane.common import Path as ConfigPath
from librelane.config import Variable, Config
from librelane.logging import warn
from librelane.state import DesignFormat
from librelane.steps import OpenROAD, OpenROADStep, OdbpyStep, Step, StepError

from .scripts.local_read_repair import (
    antenna_failures,
    check_timing,
    repair_antennas,
    repair_contacts,
)
from .scripts.read_pair_routes import route_metrics, shorten_pairs

__file_dir__ = Path(__file__).absolute().parent


class STAPostPNR(OpenROAD.STAPostPNR):
    # Keep the existing --from/--to step ID within the DFFRAM flow.
    def get_script_path(self):
        return str(__file_dir__ / "scripts" / "sta_post_pnr.tcl")

    def run(self, state_in, **kwargs):
        views, metrics = super().run(state_in, **kwargs)
        if "dffram__route__repair_passes" in state_in.metrics:
            try:
                check_timing(metrics, self.config["STA_CORNERS"])
            except ValueError as error:
                raise StepError(str(error)) from error
        return views, metrics


@Step.factory.register()
class RepairLocalRead(OpenROADStep):
    id = "DFFRAM.RepairLocalRead"
    name = "Repair and recheck local read routes"
    inputs = OpenROADStep.inputs + [DesignFormat.DEF]
    outputs = [DesignFormat.ODB, DesignFormat.DEF]
    max_passes = 16

    def get_script_path(self):
        return str(__file_dir__ / "scripts" / "repair_local_read.tcl")

    def run(self, state_in, **kwargs):
        kwargs, env = self.extract_env(kwargs)
        route = Path(state_in[DesignFormat.DEF])
        jumps = contacts = detours = 0
        for index in range(self.max_passes + 1):
            directory = Path(self.step_dir) / f"pass-{index:02d}"
            directory.mkdir(exist_ok=True)
            env["DFFRAM_AUDIT_DIR"] = str(directory)
            env["DFFRAM_ROUTE_DEF"] = str(route)
            views, metrics = super().run(
                state_in, env=env.copy(), log_to=directory / "openroad.log", **kwargs
            )
            try:
                failures = antenna_failures(directory / "antenna.rpt", metrics)
                drc = directory / "route.drc"
                if not index:
                    before = {
                        key: metrics[f"antenna__violating__{key}"]
                        for key in ("nets", "pins")
                    }
                if not failures and drc.stat().st_size == 0:
                    if not all(key in views for key in self.outputs):
                        raise StepError("Missing checked route views")
                    # Check for long detours after the antenna and contact
                    # repairs. Reopen and recheck any changed wires as usual.
                    if not detours and self.config["RT_MAX_LAYER"] == "met4":
                        design, detours = shorten_pairs(route.read_text(), directory)
                        if detours:
                            if index == self.max_passes:
                                raise StepError(f"Out of repair passes in {directory}")
                            route = directory / "candidate.def"
                            route.write_text(design)
                            continue
                    metrics.update(
                        route_metrics(Path(views[DesignFormat.DEF]).read_text())
                    )
                    metrics.update(
                        {
                            "dffram__antenna__initial_nets": before["nets"],
                            "dffram__antenna__initial_pins": before["pins"],
                            "dffram__antenna__jumpers": jumps,
                            "dffram__route__contact_moves": contacts,
                            "dffram__route__shortened_pairs": detours,
                            "dffram__route__repair_passes": index,
                        }
                    )
                    return views, metrics
                if index == self.max_passes:
                    raise StepError(
                        f"Route repair did not converge. Inspect {directory}"
                    )
                if failures:
                    design, count = repair_antennas(
                        route.read_text(),
                        failures,
                        directory,
                        self.config["RT_MAX_LAYER"],
                        first_pass=not jumps,
                    )
                    jumps += count
                else:
                    design, count = repair_contacts(route.read_text(), drc)
                    contacts += count
            except (OSError, ValueError, KeyError) as error:
                raise StepError(
                    f"Cannot close route in {directory}: {error}"
                ) from error
            route = directory / "candidate.def"
            route.write_text(design)


@Step.factory.register()
class AntennaFeedback(OpenROADStep):
    id = "DFFRAM.AntennaFeedback"
    name = "Detailed-route antenna feedback"
    outputs = []
    config_vars = OpenROADStep.config_vars + [
        Variable(
            "DFFRAM_ANTENNA_MULTIPLE",
            Decimal,
            "Select receivers whose measured/allowed antenna ratio exceeds this multiple.",
            default=Decimal(2),
        ),
        Variable(
            "DFFRAM_PROPOSE_JUMPERS",
            bool,
            "Write a separate SKY130 HD candidate DEF with short metal jumps.",
            default=False,
        ),
    ]

    def get_script_path(self):
        return str(__file_dir__ / "scripts" / "antenna_feedback.tcl")

    def run(self, state_in, **kwargs):
        views, metrics = super().run(state_in, **kwargs)
        for kind in ("nets", "pins"):
            reported = metrics[f"dffram__antenna__nominal_{kind}"]
            native = metrics[f"antenna__violating__{kind}"]
            if reported != native:
                raise StepError(
                    f"The antenna report contains {reported} violating {kind}. OpenROAD counted {native}."
                )
        if self.config["DFFRAM_PROPOSE_JUMPERS"]:
            self.run_subprocess(
                [
                    sys.executable,
                    str(__file_dir__ / "scripts" / "antenna_jumpers.py"),
                    str(self.step_dir),
                    str(Path(self.step_dir) / "jumpers"),
                    "--multiple",
                    str(self.config["DFFRAM_ANTENNA_MULTIPLE"]),
                    "--max-layer",
                    self.config["RT_MAX_LAYER"],
                    "--span",
                    "1",
                ],
                log_to=Path(self.step_dir) / "jumpers.log",
            )
        return views, metrics


@Step.factory.register()
class PlaceRAM(OdbpyStep):
    id = "DFFRAM.PlaceRAM"

    config_vars = [
        Variable(
            "RAM_SIZE",
            str,
            "The size of the RAM macro being hardened the format {words}x{bits}",
        ),
        Variable(
            "BUILDING_BLOCKS",
            str,
            "The set of building blocks being used.",
            default="ram",
        ),
        Variable(
            "DFFRAM_PREFERRED_FILLERS",
            List[str],
            "Physical-only filler or decap masters from the PDK, one per site width.",
            default=[],
        ),
        Variable(
            "DFFRAM_STRONG_OUTPUT_MUX",
            bool,
            "Select the higher-drive SKY130 HD mux only on the macro output bus.",
            default=False,
        ),
        Variable(
            "PACK_CONTROL_COLUMNS",
            bool,
            "Distribute right-side RAM control cells across occupied rows.",
            default=False,
        ),
        Variable(
            "BALANCE_MUX_ROWS",
            bool,
            "Distribute output muxes and their input diodes across two rows.",
            default=False,
        ),
        Variable(
            "WORD_ROW_LAYOUT",
            str,
            "Select hierarchical, edge, byte, paired or bit-column RAM placement.",
            default="hierarchical",
        ),
        Variable(
            "RECEIVER_DIODE_MAP",
            Optional[ConfigPath],
            "CSV of signal nets and bank-control pins to protect during word-row placement.",
        ),
    ]

    def get_script_path(self):
        return "placeram"

    def get_command(self) -> List[str]:
        raw = super().get_command() + [
            "--building-blocks",
            f"{self.config['PDK']}:{self.config['STD_CELL_LIBRARY']}:{self.config['BUILDING_BLOCKS']}",
            "--size",
            self.config["RAM_SIZE"],
        ]
        raw.insert(raw.index("placeram"), "-m")
        for master in self.config["DFFRAM_PREFERRED_FILLERS"]:
            raw.extend(["--prefer-fill", master])
        if self.config["DFFRAM_STRONG_OUTPUT_MUX"]:
            raw.append("--strong-output-mux")
        if self.config["PACK_CONTROL_COLUMNS"]:
            raw.append("--pack-control-columns")
        if self.config["BALANCE_MUX_ROWS"]:
            raw.append("--balance-mux-rows")
        if self.config["WORD_ROW_LAYOUT"] != "hierarchical":
            raw.extend(["--word-rows", self.config["WORD_ROW_LAYOUT"]])
        if self.config["RECEIVER_DIODE_MAP"] is not None:
            raw.extend(["--receiver-diode-map", str(self.config["RECEIVER_DIODE_MAP"])])
        return raw

    def run(self, state_in, **kwargs):
        kwargs, env = self.extract_env(kwargs)
        env["PYTHONPATH"] = str(__file_dir__ / "scripts" / "odbpy")
        return super().run(state_in, env=env, **kwargs)


def calculate_halo(config: Config):
    pdk = config["PDK"]
    scl = config["STD_CELL_LIBRARY"]
    horizontal_halo = config["HORIZONTAL_HALO"]
    vertical_halo = config["VERTICAL_HALO"]

    tech_info_path = os.path.join(
        __file_dir__.parent, "platforms", pdk, scl, "tech.yml"
    )
    tech_info = yaml.safe_load(open(tech_info_path))
    site_info = tech_info.get("site")

    site_width = Decimal(1)
    site_height = Decimal(1)

    if site_info is not None:
        site_width = Decimal(site_info["width"])
        site_height = Decimal(site_info["height"])

        horizontal_halo = math.ceil(horizontal_halo / site_width) * site_width
        vertical_halo = math.ceil(vertical_halo / site_height) * site_height
    else:
        if horizontal_halo != 0.0 or vertical_halo != 0.0:
            warn(
                "Note: This platform does not have site information. The halo will not be rounded up to the nearest number of sites. This may cause off-by-one issues with some tools."
            )
    return horizontal_halo, vertical_halo, site_width, site_height


@Step.factory.register()
class Floorplan(OpenROAD.Floorplan):
    id = "DFFRAM.Floorplan"

    outputs = [
        DesignFormat.ODB,
    ]

    config_vars = [
        var
        for var in OpenROAD.Floorplan.config_vars
        if var.name not in ["FP_SIZING", "CORE_AREA", "DIE_AREA"]
    ] + [
        Variable(
            "HORIZONTAL_HALO",
            type=Decimal,
            description="The space between the horizontal edges of the die area and the core area in microns.",
            units="µm",
            default=2.5,
        ),
        Variable(
            "VERTICAL_HALO",
            type=Decimal,
            description="The space between the vertical edges of the die area and the core area in microns.",
            units="µm",
            default=2.5,
        ),
        Variable(
            "MINIMUM_CORE_HEIGHT",
            type=Decimal,
            description="Minimum row and power-grid height inside the macro halo.",
            units="µm",
            default=0,
        ),
        Variable(
            "MINIMUM_HEIGHT",
            type=Decimal,
            description="A minimum height to be applied",
            default=0,
            units="µm",
        ),
    ]

    def run(self, state_in, **kwargs):
        core_width = Decimal(
            state_in.metrics.get("dffram__suggested__core_width") or 20000
        )
        core_height = Decimal(
            state_in.metrics.get("dffram__suggested__core_height") or 20000
        )

        horizontal_halo, vertical_halo, _, site_height = calculate_halo(self.config)

        min_core_height = self.config["MINIMUM_CORE_HEIGHT"]
        if min_core_height > core_height:
            core_height = math.ceil(min_core_height / site_height) * site_height

        die_width = core_width + horizontal_halo * 2
        die_height = core_height + vertical_halo * 2
        min_height = self.config["MINIMUM_HEIGHT"]
        if die_height < min_height:
            die_height = min_height
            vertical_halo = (die_height - core_height) / 2
            vertical_halo = math.ceil(vertical_halo / site_height) * site_height

        kwargs, env = self.extract_env(kwargs)

        env["DIE_AREA"] = f"0 0 {die_width} {die_height}"
        env["CORE_AREA"] = (
            f"{horizontal_halo} {vertical_halo} {horizontal_halo + core_width} {vertical_halo + core_height}"
        )
        env["FP_SIZING"] = "absolute"
        return super().run(state_in, env=env, **kwargs)
