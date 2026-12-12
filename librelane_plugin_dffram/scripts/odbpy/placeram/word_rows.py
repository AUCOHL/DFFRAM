# SPDX-License-Identifier: Apache-2.0
import re
from collections import defaultdict

from .data import Word
from .placeable import DataError, Placeable


def byte_lane(instance, byte_count):
    name = instance.getName().replace("\\", "")
    byte = re.search(
        r"\b(?:OUTREG_BYTE|BYTE|M|WEBUF|FBUFENBUF[01]|TIE[01]|Do_CLKBUF)\[(\d+)\]", name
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
    """Place whole words on rows and keep each control within its bank."""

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
        if layout == "paired" and word_count % 2:
            raise DataError("Paired placement requires an even number of words.")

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
        bank_order = [
            (range(first, end), cell)
            for first, end, cells in self.control_groups()
            for cell in cells
        ]
        # A wide top-level buffer placed last can set the width of the entire die.
        # Try it earlier while preserving the eligible bank rows for every cell.
        width_order = sorted(
            bank_order, key=lambda item: -item[1].getMaster().getWidth()
        )
        bank_width, bank_controls = self.distribute_bytes(bank_order, byte_count)
        width, controls = self.distribute_bytes(width_order, byte_count)
        return controls if width < bank_width else bank_controls

    def distribute_bytes(self, ordered_cells, byte_count):
        controls = [[[] for _ in range(byte_count)] for _ in self.words]
        lane_widths = [[0] * byte_count for _ in self.words]
        row_widths = [0] * len(self.words)
        for eligible_rows, cell in ordered_cells:
            lane = byte_lane(cell, byte_count)
            if lane is None:
                row = min(eligible_rows, key=row_widths.__getitem__)
                # The word's clock and select buffers sit just beyond its last byte.
                lane = byte_count - 1
            else:
                row = min(
                    eligible_rows, key=lambda i: (row_widths[i], lane_widths[i][lane])
                )
            controls[row][lane].append(cell)
            width = cell.getMaster().getWidth()
            lane_widths[row][lane] += width
            row_widths[row] += width
        return max(row_widths), controls

    def place(self, row_list, start_row=0):
        if self.layout == "edge":
            for i, word in enumerate(self.words, start_row):
                word.place(row_list, i)
            for first, end, cells in self.control_groups():
                bank = row_list[start_row + first : start_row + end]
                for cell in cells:
                    min(bank, key=lambda row: row.width).place(cell)
            return start_row + len(self.words)

        word_count = len(self.words)
        row_count = word_count // 2 if self.layout == "paired" else word_count
        for i, (word, controls) in enumerate(zip(self.words, self.byte_controls())):
            # In a paired array the second half runs back down the rows.
            row = i if i < row_count else word_count - 1 - i
            word.place(row_list, start_row + row, byte_controls=controls)
        return start_row + row_count
