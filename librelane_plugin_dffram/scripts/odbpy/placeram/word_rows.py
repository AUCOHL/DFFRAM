# SPDX-License-Identifier: Apache-2.0
import re
from collections import defaultdict

from .data import Word
from .placeable import DataError, Placeable


def byte_lane(instance, byte_count):
    name = instance.getName().replace("\\", "")
    byte = re.search(
        r"\b(?:OUTREG_BYTE|BYTE|M|WEBUF|FBUFENBUF0|TIE0|Do_CLKBUF)\[(\d+)\]", name
    )
    if byte:
        index = int(byte[1])
    else:
        bit = re.search(r"\b(?:DIBUF|DIODE_DI)\[(\d+)\]", name)
        if not bit:
            return None
        index = int(bit[1]) // 8
    return index if index < byte_count else None


class WordRows(Placeable):
    """Place one word per row and keep each control within the rows of its bank."""

    def __init__(self, instances, word_count, layout):
        self.layout = layout
        words = defaultdict(list)
        control = []
        for inst in instances:
            name = inst.getName().replace("\\", "")
            word = re.match(r"^(.*?\bWORD\[\d+\]\.W)\.", name)
            if word:
                words[word[1]].append(inst)
            else:
                control.append((name, inst))
        if len(words) != word_count:
            raise DataError(f"Expected {word_count} word groups, found {len(words)}.")

        names = sorted(
            words, key=lambda name: tuple(map(int, re.findall(r"\[(\d+)\]", name)))
        )
        self.words = [Word(words[name]) for name in names]
        banks = defaultdict(list)
        for row, name in enumerate(names):
            path = name.split(".")
            for depth in range(len(path)):
                banks[tuple(path[:depth])].append(row)

        self.controls = defaultdict(list)
        for name, inst in control:
            path = tuple(name.split("."))
            while path not in banks:
                path = path[:-1]
            indices = banks[path]
            self.controls[indices[0], indices[-1] + 1].append(inst)

    def control_groups(self):
        # Larger banks can fill the space left by controls local to a slice.
        for first, end in sorted(
            self.controls, key=lambda span: (span[1] - span[0], span[0])
        ):
            yield first, end, sorted(
                self.controls[first, end],
                key=lambda inst: (-inst.getMaster().getWidth(), inst.getName()),
            )

    def byte_controls(self):
        byte_count = len(self.words[0].bytes)
        controls = [[[] for _ in range(byte_count)] for _ in self.words]
        lane_widths = [[0] * byte_count for _ in self.words]
        row_widths = [0] * len(self.words)
        for first, end, cells in self.control_groups():
            for cell in cells:
                lane = byte_lane(cell, byte_count)
                if lane is None:
                    row = min(range(first, end), key=row_widths.__getitem__)
                    lane = min(range(byte_count), key=lane_widths[row].__getitem__)
                else:
                    row = min(
                        range(first, end),
                        key=lambda i: (row_widths[i], lane_widths[i][lane]),
                    )
                controls[row][lane].append(cell)
                width = cell.getMaster().getWidth()
                lane_widths[row][lane] += width
                row_widths[row] += width
        return controls

    def place(self, row_list, start_row=0):
        if self.layout == "byte":
            for i, (word, controls) in enumerate(
                zip(self.words, self.byte_controls()), start_row
            ):
                word.place(row_list, i, byte_controls=controls)
        else:
            for i, word in enumerate(self.words, start_row):
                word.place(row_list, i)
            for first, end, cells in self.control_groups():
                bank = row_list[start_row + first : start_row + end]
                for cell in cells:
                    min(bank, key=lambda row: row.width).place(cell)
        return start_row + len(self.words)
