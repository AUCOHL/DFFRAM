# SPDX-License-Identifier: Apache-2.0
"""Connect and reserve SKY130 HD antenna diodes on explicitly named receiver nets."""

import csv
from collections import defaultdict

import odb

from .placeable import DataError


def logical(name):
    return name.replace("\\", "")


def read_receivers(filename, cells, diode_master):
    receivers = []
    seen = set()
    with open(filename, newline="") as source:
        reader = csv.DictReader(source)
        if not {"net", "pin"}.issubset(reader.fieldnames or []):
            raise DataError(f"{filename} requires net and pin columns.")
        for row in reader:
            pin = logical((row["pin"] or "").strip())
            expected_net = logical((row["net"] or "").strip())
            instance_name, _, terminal_name = pin.rpartition("/")
            instance = cells.get(instance_name)
            terminal = instance.findITerm(terminal_name) if instance else None
            if (
                terminal is None
                or terminal.getMTerm().getIoType() != "INPUT"
                or terminal.getMTerm().getSigType() not in ("SIGNAL", "CLOCK")
                or instance.getMaster().getName() == diode_master
            ):
                raise DataError(
                    f"{filename}:{reader.line_num}: unknown bank input {pin}"
                )
            net = terminal.getNet()
            if net is None or logical(net.getName()) != expected_net:
                raise DataError(
                    f"{filename}:{reader.line_num}: {pin} is not on {row['net']}"
                )
            if pin in seen:
                raise DataError(
                    f"{filename}:{reader.line_num}: repeated receiver {pin}"
                )
            seen.add(pin)
            receivers.append((instance, net))
    return receivers


def receiver_diodes(controls, filename, *, automatic=None):
    diode_master = "sky130_fd_sc_hd__diode_2"
    if filename:
        cells = {logical(cell.getName()): cell for cell in controls}
        receivers = read_receivers(filename, cells, diode_master)
    else:
        receivers = automatic(controls) if automatic else []
    if not receivers:
        return {}, set()
    existing = {
        cell.getName(): cell
        for cell in controls
        if cell.getMaster().getName() == diode_master
    }
    template = next(iter(existing.values()), receivers[0][0])
    master = template.getMaster().getLib().findMaster(diode_master)
    if master is None:
        raise DataError(f"Required antenna cell {diode_master} is unavailable.")
    block = template.getBlock()

    # Reserve an existing diode only once, even when several receivers share a net.
    assigned = set()
    companions = defaultdict(list)
    created = 0
    for index, (receiver, net) in enumerate(receivers):
        name = f"DFFRAM_ANTENNA_{index}"
        diode = block.findInst(name)
        if diode is not None:
            if diode.getMaster().getName() != diode_master:
                raise DataError(f"{name} already names a different cell.")
        else:
            candidates = [
                term.getInst().getName()
                for term in net.getITerms()
                if term.getMTerm().getName() == "DIODE"
                and term.getInst().getName() in existing
                and term.getInst().getName() not in assigned
                and not term.getInst().getName().startswith("DFFRAM_ANTENNA_")
            ]
            if candidates:
                diode = existing[min(candidates)]
            else:
                diode = odb.dbInst_create(block, master, name)
                diode.findITerm("DIODE").connect(net)
                for term in template.getITerms():
                    master_pin = term.getMTerm()
                    if (
                        master_pin.getSigType() in ("POWER", "GROUND")
                        and term.getNet() is not None
                    ):
                        diode.findITerm(master_pin.getName()).connect(term.getNet())
                created += 1

        diode_net = diode.findITerm("DIODE").getNet()
        if (
            diode_net is None
            or diode_net.getName() != net.getName()
            or diode.getName() in assigned
        ):
            raise DataError(
                f"{diode.getName()} cannot protect {receiver.getName()} on {net.getName()}."
            )
        assigned.add(diode.getName())
        companions[receiver.getName()].append(diode)
    print(f"Reserved {len(assigned)} receiver diodes, including {created} new cells.")
    return companions, assigned
