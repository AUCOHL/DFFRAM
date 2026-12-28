# SPDX-License-Identifier: Apache-2.0
"""Bit-column placement for the SKY130 local 1RW1R read trees."""

import re
from collections import defaultdict

from .antenna import logical, receiver_diodes
from .placeable import DataError, Placeable
from .row import Row


def protected_inputs(name):
    """Predict the long inter-bank connections from the generated hierarchy."""
    if ".SLICE[" in name:
        return ()
    if ".BANK[" in name:
        if name.endswith((".WRITE", ".ENABLE", ".SELECT", ".DELAY")):
            return ("A",)
        if ".DIRECT_CLOCK." in name or re.search(r"\.A\[\d+\]$", name):
            return ("A",)
        return ()
    if name.endswith(".MERGE"):
        return ("A", "B", "C", "D")
    if name.endswith(".COMBINE"):
        return ("A", "B")
    if name.endswith(".OUT"):
        return ("D",)
    if name.endswith((".ROOT", ".DATA", ".CAPTURE", ".CLKBUF", ".MASK", ".HIGH")):
        return ("A",)
    if name.startswith(("ARRAY.ADDR", "ARRAY.WE[", "ARRAY.EN[", "ARRAY.REPEATERS.")):
        return ("A",)
    return ()


def local_receivers(instances):
    """Place a diode at each predicted receiver within the SDC fanout budget."""
    nets = defaultdict(list)
    for inst in instances:
        for pin in protected_inputs(logical(inst.getName())):
            term = inst.findITerm(pin)
            if term is None or term.getNet() is None:
                raise DataError(f"Missing local read connection {inst.getName()}/{pin}")
            net = term.getNet()
            nets[logical(net.getName())].append((inst, net))

    receivers = []
    for name in sorted(nets):
        candidates = nets[name]
        net = candidates[0][1]
        loads = sum(
            term.getMTerm().getIoType() == "INPUT"
            and term.getInst().getMaster().getName() != "sky130_fd_sc_hd__diode_2"
            for term in net.getITerms()
        )
        candidates.sort(key=lambda pair: logical(pair[0].getName()), reverse=True)
        receivers.extend(candidates[: max(0, 10 - loads)])
    return receivers


class LocalRead(Placeable):
    """Each slice has eight storage rows and two shared routing/logic rows."""

    def __init__(self, instances, word_count, receiver_diode_map):
        self.instances = instances
        self.slices = word_count // 8
        self.receiver_diode_map = receiver_diode_map

    def location(self, name):
        # Each pair of words shares one AOI cell per read port. Put port
        # zero on the even word and port one on the odd one.
        fields = {key: int(index) for key, index in re.findall(r"(\w+)\[(\d+)\]", name)}
        # The capture flops and the final merges belong near the middle,
        # not all the way out at the ends of the shared data lines.
        first, count = self.slices // 2 - 4, 8
        if "BANK" in fields:
            first, count = 4 * fields["BANK"], 4
        elif ".FOUR.DECODE.D" in name:
            first, count = 4 * int(name[-1]), 4
        elif "HALF" in fields:
            first, count = 16 * fields["HALF"] + 4, 8
        if ".WRITE_CLOCK." in name:
            # Keep the delay cell and its inverter on the same bank row.
            return 16, ((first + 2) * 10 + 4,)
        if "SLICE" in fields:
            first += fields["SLICE"]
            count = 1
        byte = fields.get("BYTE")
        bit = fields.get("BIT")
        if byte is not None:
            bit = byte * 8 + (4 if bit is None else bit)
        if bit is None:
            bit = 16

        word = fields.get("WORD")
        if "PAIR" in fields:
            word = fields["PAIR"] * 2 + fields["PORT"]
        if ".SLICE[" in name and ".DECODE.D" in name:
            word = int(name[-1])
        if word is not None:
            return bit, (first * 10 + word + (2 if word >= 4 else 0),)

        # Locate shared gates close to the bit lines they serve.
        rows = tuple(
            10 * s + offset for s in range(first, first + count) for offset in (4, 5)
        )
        return bit, rows

    def place(self, row_list, start_row=0):
        rows = row_list[start_row : start_row + 10 * self.slices]
        if len(rows) != 10 * self.slices:
            raise DataError("Insufficient rows for the local read array.")
        companions, assigned = receiver_diodes(
            self.instances, self.receiver_diode_map, automatic=local_receivers
        )
        columns = defaultdict(list)
        for inst in self.instances:
            if inst.getName() in assigned:
                continue
            name = inst.getName().replace("\\", "")
            column, eligible = self.location(name)
            columns[column].append((eligible, inst))
        for bit in range(32):
            # Allocate local gates first, then distribute the shared trees
            # among rows with spare capacity inside their own banks.
            for eligible, cell in sorted(
                columns[bit],
                key=lambda item: (
                    len(item[0]),
                    -item[1].getMaster().getWidth(),
                    item[1].getName(),
                ),
            ):
                row = min((rows[i] for i in eligible), key=lambda r: r.width)
                row.place_with_diodes(cell, companions.get(cell.getName(), ()))
            if bit % 8 == 7:
                for first in range(0, len(rows), 10):
                    Row.fill_rows(rows, first, first + 10)
        return start_row + len(rows)
