# SPDX-License-Identifier: Apache-2.0
import re
from collections import defaultdict

from .antenna import receiver_diodes
from .data import Word
from .placeable import DataError, Placeable
from .row import Row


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


def control_column(cell, byte_count):
    name = cell.getName().replace("\\", "")
    mux_diode = re.search(r"\bM\[(\d+)\]\.DIODE_A[0-3]MUX\[(\d+)\]", name)
    if mux_diode:
        # Different libraries number these pins within the byte or across the whole bus.
        return "bit", 8 * int(mux_diode[1]) + int(mux_diode[2]) % 8
    local_select = re.search(r"(?:SELECT[01]BUF|ENBYTE[01])\[(\d+)\]", name)
    if local_select:
        return "byte", int(local_select[1])
    bit = re.search(r"(?:READBIT|FLOATBUF[01]|DIBUF|DIODE_DI)\[(\d+)\]", name)
    if bit:
        return "bit", int(bit[1])
    byte = byte_lane(cell, byte_count)
    if byte is None:
        return "word", 0
    local_bit = re.search(r"(?:Do_FF|DIODE|MUX)\[(\d+)\]$", name)
    if local_bit:
        return "bit", byte * 8 + int(local_bit[1])
    return "byte", byte


class WordRows(Placeable):
    """Place whole words on rows and keep each control within its bank."""

    def __init__(self, instances, word_count, layout, receiver_diode_map=None):
        self.layout = layout
        self.receiver_diode_map = receiver_diode_map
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

    def protection_diodes(self):
        if not self.receiver_diode_map:
            return {}, set()
        cells = [cell for group in self.controls.values() for cell in group]
        return receiver_diodes(cells, self.receiver_diode_map)

    def byte_controls(self):
        byte_count = len(self.words[0].bytes)
        companions, assigned = self.protection_diodes()
        bank_order = []
        for first, end, cells in self.control_groups():
            rows = range(first, end)
            for cell in cells:
                if cell.getName() in assigned:
                    continue
                diodes = companions.get(cell.getName(), ())
                width = cell.getMaster().getWidth()
                width += sum(diode.getMaster().getWidth() for diode in diodes)
                bank_order.append((rows, cell, diodes, width))
        # A wide top-level buffer placed last can set the width of the entire die.
        # Try it earlier while preserving the eligible bank rows for every cell.
        width_order = sorted(bank_order, key=lambda item: -item[3])
        bank_width, bank_controls = self.distribute_bytes(bank_order, byte_count)
        width, controls = self.distribute_bytes(width_order, byte_count)
        return controls if width < bank_width else bank_controls

    def distribute_bytes(self, ordered_cells, byte_count):
        controls = [[[] for _ in range(byte_count)] for _ in self.words]
        lane_widths = [[0] * byte_count for _ in self.words]
        row_widths = [0] * len(self.words)
        for eligible_rows, cell, diodes, width in ordered_cells:
            lane = byte_lane(cell, byte_count)
            if lane is None:
                row = min(eligible_rows, key=row_widths.__getitem__)
                # The word's clock and select buffers sit just beyond its last byte.
                lane = byte_count - 1
            else:
                row = min(
                    eligible_rows, key=lambda i: (row_widths[i], lane_widths[i][lane])
                )
            controls[row][lane].append((cell, diodes))
            lane_widths[row][lane] += width
            row_widths[row] += width
        return max(row_widths), controls

    def place_columns(self, row_list, start_row):
        # Insert a row of shared cells between the two halves of each eight-word slice.
        count = len(self.words)
        if count % 8:
            raise DataError("Bit-column placement requires complete eight-word slices.")
        byte_count = len(self.words[0].bytes)
        folds = 4 if self.layout == "folded" else 1
        if byte_count % folds:
            raise DataError("The folded layout requires equal byte groups on each row.")
        bytes_per_fold = byte_count // folds
        rows = row_list[start_row : start_row + count // 8 * 9 * folds]

        # Each eight-word slice has a control row between words 3 and 4.
        # Folding a wide word stacks four such row groups on top of each other.
        def row_for(index, fold):
            slice_index, offset = divmod(index, 8)
            return (slice_index * folds + fold) * 9 + offset + (offset >= 4)

        companions, assigned = self.protection_diodes()
        groups = defaultdict(list)
        for first, end, cells in self.control_groups():
            bank_rows = rows[first // 8 * 9 * folds : end // 8 * 9 * folds]
            for cell in cells:
                if cell.getName() in assigned:
                    continue
                key = control_column(cell, byte_count)
                eligible = bank_rows
                if key[0] != "word":
                    byte = key[1] // 8 if key[0] == "bit" else key[1]
                    fold = byte // bytes_per_fold
                    eligible = bank_rows[fold * 9 + 4 :: 9 * folds]
                groups[key].append((cell, eligible))

        def place_controls(key):
            for cell, eligible in groups[key]:
                row = min(eligible, key=lambda row: row.width)
                row.place_with_diodes(cell, companions.pop(cell.getName(), ()))

        for byte in range(byte_count):
            fold = byte // bytes_per_fold
            for bit in range(8):
                for first in range(fold * 9, len(rows), 9 * folds):
                    word_row, shared_row = rows[first], rows[first + 4]
                    if shared_row.x < word_row.x:
                        Row.fill_rows([word_row, shared_row], 0, 2)
                for index, word in enumerate(self.words):
                    word.bytes[byte].bits[bit].place(rows, row_for(index, fold))
                place_controls(("bit", byte * 8 + bit))
            for index, word in enumerate(self.words):
                word.bytes[byte].place_controls(rows[row_for(index, fold)])
            place_controls(("byte", byte))
        for index, word in enumerate(self.words):
            word.place_controls(rows[row_for(index, folds // 2)])
        place_controls(("word", 0))
        if companions:
            raise DataError(f"Unplaced antenna receivers: {', '.join(companions)}")
        return start_row + len(rows)

    def place(self, row_list, start_row=0):
        if self.layout in ("columns", "folded"):
            return self.place_columns(row_list, start_row)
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
