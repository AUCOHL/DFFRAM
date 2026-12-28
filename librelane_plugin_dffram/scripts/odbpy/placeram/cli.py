# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo

import os
from pathlib import Path
import re
import traceback

try:
    import odb
    import utl
    from openroad import Tech, Design
except ImportError:
    print("""
        placeram needs to be inside OpenROAD:

        openroad -python -m placeram [args]
        """)
    exit(os.EX_CONFIG)

try:
    import click
except ImportError:
    print("You need to install click: python3 -m pip install click")
    exit(os.EX_CONFIG)

try:
    import yaml
except ImportError:
    print("You need to install pyyaml: python3 -m pip install pyyaml")
    exit(os.EX_CONFIG)

from . import data
from .row import Row

from .util import eprint
from .reg_data import DFFRF
from .word_rows import WordRows
from .local_read import LocalRead


class Placer:
    def __init__(
        self,
        odb_in,
        word_count,
        word_width,
        register_file,
        fill_cell_data,
        tap_distance,
        pack_control_columns=False,
        balance_mux_rows=False,
        word_rows=None,
        receiver_diode_map=None,
        preferred_fillers=(),
        strong_output_mux=False,
    ):
        # Initialize Database
        self.ord_tech = Tech()
        self.design = Design(self.ord_tech)
        self.db = self.ord_tech.getDB()

        odb.read_db(self.db, odb_in)

        # Technology Setup
        self.libs = self.db.getLibs()
        self.cells = []
        for lib in self.libs:
            self.cells += lib.getMasters()

        ## Extract the fill cells for later use
        ### We use decap cells to substitute fills wherever possible.
        self.block = self.db.getChip().getBlock()
        rows = self.block.getRows()
        regular_site = rows[0].getSite()
        site_width = regular_site.getWidth()
        tap_pattern = fill_cell_data.get("tap")
        tap_width = None
        self.fill_cells_by_sites = {}
        for kind in ("fill", "decap", "tap"):
            pattern = fill_cell_data.get(kind)
            if pattern is None:
                continue
            for cell in self.cells:
                if not re.match(pattern, cell.getName()):
                    continue
                # Some library suffixes are drive/nominal sizes. Use the LEF geometry.
                sites, remainder = divmod(cell.getWidth(), site_width)
                if remainder or not sites:
                    raise ValueError(
                        f"{cell.getName()} does not occupy whole placement sites"
                    )
                self.fill_cells_by_sites[sites] = cell
                if kind == "tap":
                    tap_width = sites

        if tap_pattern and (tap_width is None or not tap_distance):
            raise ValueError("The configured well-tap cell and spacing are required")
        if 1 not in self.fill_cells_by_sites:
            raise ValueError(
                "A single-site filler is required to close placement row gaps"
            )
        self.preferred_fillers = set(preferred_fillers)
        by_name = {master.getName(): master for master in self.cells}
        selected_widths = set()
        for name in preferred_fillers:
            master = by_name.get(name)
            if master is None:
                raise ValueError(f"Filler {name} is missing from the loaded PDK LEFs")
            if any(
                pin.getSigType() not in ("POWER", "GROUND")
                for pin in master.getMTerms()
            ):
                raise ValueError(f"Filler {name} has signal pins")
            site = master.getSite()
            if (
                site is None
                or site.getName() != regular_site.getName()
                or master.getHeight() != regular_site.getHeight()
            ):
                raise ValueError(f"Filler {name} does not fit the placement row")
            sites, remainder = divmod(master.getWidth(), regular_site.getWidth())
            if not sites or remainder or sites == tap_width or sites in selected_widths:
                raise ValueError(
                    f"Invalid, duplicate or reserved tap width for filler {name}"
                )
            self.fill_cells_by_sites[sites] = master
            selected_widths.add(sites)

        fill_cell_sizes = list(self.fill_cells_by_sites)

        if strong_output_mux:
            # Resize just the drivers of the macro pins. This happens before measuring the rows.
            target = self.db.findMaster("sky130_fd_sc_hd__mux4_4")
            if target is None:
                raise ValueError(
                    "The SKY130 HD drive-4 mux is missing from the loaded LEF"
                )
            outputs = [
                term
                for term in self.block.getBTerms()
                if re.fullmatch(r"Do0\[\d+\]", term.getName())
            ]
            if len(outputs) != word_width:
                raise ValueError(
                    f"Expected {word_width} read-data pins, found {len(outputs)}"
                )
            for output in outputs:
                drivers = [
                    pin.getInst()
                    for pin in output.getNet().getITerms()
                    if pin.getMTerm().getIoType() == "OUTPUT"
                ]
                if len(drivers) != 1 or drivers[0].getMaster().getName() not in (
                    "sky130_fd_sc_hd__mux4_1",
                    target.getName(),
                ):
                    raise ValueError(
                        f"{output.getName()} must have a single SKY130 HD mux4 driver"
                    )
                if drivers[0].getMaster().getName() != target.getName():
                    drivers[0].swapMaster(target)
                    if drivers[0].getMaster().getName() != target.getName():
                        raise ValueError(
                            f"Could not resize driver of {output.getName()}"
                        )
        self.instances = self.block.getInsts()
        eprint("Found %i instances…" % len(self.instances))

        def create_fill(name, sites=1):
            fill_cell = self.fill_cells_by_sites[sites]
            return odb.dbInst_create(self.block, fill_cell, name)

        self.micron_in_dbus: int = self.block.getDefUnits()
        tap_distance = (
            self.micron_in_dbus * tap_distance if tap_pattern else float("inf")
        )

        self.rows = Row.from_odb(
            rows,
            regular_site,
            tap_distance,
            create_fill,
            fill_cell_sizes,
            tap_pattern,
            tap_width,
        )

        # OpenROAD may insert a top-level high tie for constants in the flattened netlist.
        self.high_tie = self.block.findInst("TIE_ONE_one_")
        logic_instances = [
            inst for inst in self.instances if inst.getName() != "TIE_ONE_one_"
        ]
        if register_file:
            self.hierarchy = DFFRF(logic_instances)
        elif word_rows == "local":
            self.hierarchy = LocalRead(logic_instances, word_count, receiver_diode_map)
        elif word_rows:
            self.hierarchy = WordRows(
                logic_instances, word_count, word_rows, receiver_diode_map
            )
        else:
            self.hierarchy = data.create_hierarchy(
                logic_instances, word_count, pack_control_columns, balance_mux_rows
            )

        self.fill_cell_data = fill_cell_data

    def represent(self, file):
        self.hierarchy.represent(file=file)

    def place(self):
        eprint("Starting placement…")
        print(f"Placing across {len(self.rows)} rows…")
        if self.high_tie is not None:
            self.rows[0].place(self.high_tie)
        last_row = self.hierarchy.place(self.rows)
        unplaced = [inst.getName() for inst in self.instances if not inst.isPlaced()]
        if unplaced:
            raise data.DataError(
                f"{len(unplaced)} instances left unplaced, including {', '.join(unplaced[:5])}"
            )

        print(f"Placement concluded with {last_row} rows…")
        Row.fill_rows(self.rows, 0, last_row)

        # We can't rely on the fact that a placeable will probably fill
        # before returning and pick the width of the nth row or whatever.
        width_dbus: int = 0
        for row in self.rows:
            width_dbus = max(row.width, width_dbus)

        height_dbus: int = self.rows[last_row - 1].ymax - self.rows[0].y

        self.core_width = width_dbus / self.micron_in_dbus
        self.core_height = height_dbus / self.micron_in_dbus

        utl.metric_float("dffram__suggested__core_width", self.core_width)
        utl.metric_float("dffram__suggested__core_height", self.core_height)

        eprint(
            "Placement concluded with core area of %fµm x %fµm."
            % (self.core_width, self.core_height)
        )

        # resizing doesn't work - rows widths are immutable from python
        # # resize
        # width_margin: int = self.rows[0].x
        # height_margin: int = self.rows[0].y
        # die_height_dbus = height_dbus + height_margin * 2
        # die_width_dbus = width_dbus + width_margin * 2

        # die_rect = odb.Rect(0, 0, die_width_dbus, die_height_dbus)
        # self.block.setDieArea(die_rect)
        # for row in self.block.getRows():
        #     _, row_y = row.getOrigin()
        #     if row_y >= width_dbus + width_margin:
        #         odb.dbRow.destroy(row)

        # calculate density
        die_width = self.block.getDieArea().dx() / self.micron_in_dbus
        die_height = self.block.getDieArea().dy() / self.micron_in_dbus
        die_area = die_width * die_height

        logical_area: float = 0
        for cell in self.block.getInsts():
            master = cell.getMaster()
            master_name = master.getName()
            if master_name in self.preferred_fillers:
                continue
            type = "nonfiller"
            for incoming_type, rx in self.fill_cell_data.items():
                if re.match(rx, master_name) is not None:
                    type = incoming_type
                    break
            if type not in ["nonfiller"]:
                continue
            width = master.getWidth() / self.micron_in_dbus
            height = master.getHeight() / self.micron_in_dbus
            logical_area += width * height

        self.density = logical_area / die_area
        utl.metric_float("dffram__logic__density", self.density)

        eprint("Density: %.2f%%" % (self.density * 100))
        eprint("Done.")

    def write_db(self, output):
        return odb.write_db(self.db, output) == 1

    def write_def(self, output):
        return odb.write_def(self.block, output) == 1


def check_readable(file):
    with open(file, "r"):
        pass


@click.command()
@click.option("-o", "--output-odb", required=True)
@click.option("--output-def", type=str, required=False, default=None)
@click.option("-s", "--size", required=True, help="RAM Size (ex. 8x32, 16x32…)")
@click.option(
    "--prefer-fill",
    multiple=True,
    help="Preferred PDK filler master for its physical width.",
)
@click.option("--strong-output-mux", is_flag=True)
@click.option("--pack-control-columns", is_flag=True)
@click.option("--balance-mux-rows", is_flag=True)
@click.option(
    "--word-rows",
    type=click.Choice(["edge", "byte", "paired", "columns", "folded", "local"]),
)
@click.option("--receiver-diode-map", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-r",
    "--represent",
    required=False,
    help="File to print out text representation of hierarchy to. (Pass /dev/stderr or /dev/stdout for stderr or stdout.)",
)
@click.option(
    "-b",
    "--building-blocks",
    default="sky130A:sky130_fd_sc_hd:ram",
    help="Format <pdk>:<scl>:<name> : Name of the building blocks to use.",
)
@click.option(
    "-l",
    "--input-lef",
    default=[],
    help="Input LEF files (ignored)",
    multiple=True,
    type=str,
)
@click.argument("odb_in", required=True, nargs=1)
def cli(
    output_odb,
    output_def,
    input_lef,
    size,
    represent,
    building_blocks,
    odb_in,
    pack_control_columns,
    balance_mux_rows,
    word_rows,
    receiver_diode_map,
    prefer_fill,
    strong_output_mux,
):
    pdk, scl, blocks = building_blocks.split(":")
    source_root = Path(__file__).resolve().parents[4]
    platform_tech_file = os.path.join(source_root, "platforms", pdk, scl, "tech.yml")
    if not os.path.isfile(platform_tech_file):
        eprint("Platform %s not found." % pdk)
        exit(os.EX_NOINPUT)

    blocks_config_file = os.path.join(source_root, "models", blocks, "config.yml")
    blocks_config = yaml.safe_load(open(blocks_config_file))

    register_file = blocks_config.get("register_file") or False

    m = re.match(r"(\d+)x(\d+)", size)
    if m is None:
        eprint("Invalid RAM size '%s'." % size)
        exit(os.EX_USAGE)
    words = int(m[1])
    word_length = int(m[2])
    if words % 8 != 0 or words == 0:
        eprint(
            "WARNING: Word count must be a non-zero multiple of 8. Results may be unexpected."
        )
    if word_length % 8 != 0 or words == 0:
        eprint(
            "WARNING: Word length must be a non-zero multiple of 8. Results may be unexpected."
        )

    platform_tech_config = yaml.safe_load(open(platform_tech_file))

    tap_distance = platform_tech_config.get("tap_distance")

    for input in [odb_in]:
        check_readable(input)

    fill_cell_data = platform_tech_config["fills"]

    placer = Placer(
        odb_in,
        words,
        word_length,
        register_file,
        fill_cell_data,
        tap_distance,
        pack_control_columns,
        balance_mux_rows,
        word_rows,
        receiver_diode_map,
        prefer_fill,
        strong_output_mux,
    )

    if represent is not None:
        with open(represent, "w") as f:
            placer.represent(f)

    placer.place()

    if not placer.write_db(output_odb):
        eprint("Failed to write output ODB file.")
        exit(os.EX_IOERR)

    eprint("Wrote to %s." % output_odb)

    if output_def is not None:
        if not placer.write_def(output_def):
            eprint("Failed to write output DEF file.")
            exit(os.EX_IOERR)

    eprint("Done.")


def main():
    try:
        cli()
    except Exception:
        eprint("An unhandled exception has occurred.", traceback.format_exc())
        exit(os.EX_UNAVAILABLE)
