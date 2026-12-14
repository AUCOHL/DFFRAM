# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2022, The American University in Cairo
from .row import Row
from .util import d2a
from .placeable import Placeable

from odb import dbInst as Instance

from typing import List
from itertools import zip_longest

P = Placeable
S = Placeable.Sieve


class Mux(Placeable):
    """
    Constraint: The number of selection buffers is necessarily == the number of bytes.
    """

    def __init__(self, instances: List[Instance], balance_rows: bool = False):
        self.balance_rows = balance_rows
        self.sieve(
            instances,
            [
                S(variable="reset_tie"),
                S(variable="sel_diodes", groups=["selection_line"]),
                S(variable="selregs", groups=["selection_line"]),
                S(variable="selbufs", groups=["selection_line", "byte"]),
                # A library can implement one bit's mux with several leaf cells.
                S(variable="muxes", groups=["byte", "bit", "leaf"]),
                S(
                    variable="mux_input_diodes",
                    groups=["byte", "bit", "line"],
                    group_rx_order=[1, 3, 2],
                ),
            ],
        )
        self.dicts_to_lists()

    def place(self, row_list: List[Row], start_row: int = 0):
        current_row = start_row

        row = row_list[current_row]
        diode_row = None

        fill_from = current_row
        row_increment = 1

        if len(self.sel_diodes) or len(self.mux_input_diodes):
            row = row_list[current_row + 1]
            diode_row = row_list[current_row]
            row_increment = 2

        fill_to = current_row + row_increment

        if self.reset_tie is not None:
            row.place(self.reset_tie)

        # the selection registers go in front of the buffers they drive
        for diode, reg, line_buffers in zip_longest(
            self.sel_diodes, self.selregs, self.selbufs
        ):
            if diode is not None:
                diode_row.place(diode)
            if reg is not None:
                row.place(reg)
            for buf in line_buffers:
                row.place(buf)
            Row.fill_rows(row_list, fill_from, fill_to)

        balance = self.balance_rows and diode_row is not None
        for byte, bit_muxes in enumerate(self.muxes):
            byte_diodes = self.mux_input_diodes[byte] if self.mux_input_diodes else []
            for mux_cells, line_diodes in zip_longest(bit_muxes, byte_diodes):
                # Put the mux on the shorter row and its input diodes opposite it.
                mux_row, inputs_row = row, diode_row
                if balance and line_diodes and diode_row.x < row.x:
                    mux_row, inputs_row = diode_row, row
                for cell in mux_cells:
                    mux_row.place(cell)
                if line_diodes is not None:
                    for diode in line_diodes:
                        inputs_row.place(diode)
                if not balance:
                    Row.fill_rows(row_list, fill_from, fill_to)
            if balance:
                Row.fill_rows(row_list, fill_from, fill_to)

        return current_row + row_increment


class Decoder3x8(Placeable):
    def __init__(self, instances: List[Instance]):
        self.sieve(
            instances,
            [
                S(variable="enbuf"),
                S(variable="and_gates", groups=["gate"]),
                S(variable="abufs", groups=["address_bit"]),
                S(variable="invs", groups=["gate"]),
            ],
        )
        self.dicts_to_lists()

    def place(self, row_list: List[Row], start_row: int = 0):
        """
        By placing this decoder, you agree that rows[start_row:start_row+7]
        are at the sole mercy of this function.
        """

        ands_placeable = self.and_gates
        buffers_placeable = [*self.abufs, self.enbuf, None, None, None, None]
        invs_placeable = self.invs

        for i in range(8):
            r = row_list[start_row + i]
            r.place(ands_placeable[i])
            buf = buffers_placeable[i]
            if i < len(self.invs):
                r.place(invs_placeable[i])
            if buf is not None:
                r.place(buf)

        return start_row + 8


class Decoder2x4(Placeable):
    def __init__(self, instances):
        self.sieve(
            instances,
            [
                S(
                    variable="and_gates",
                    groups=["address_bit"],
                ),
                S(
                    variable="invs",
                    groups=["address_bit"],
                ),
            ],
        )
        self.dicts_to_lists()

    def place(self, row_list, start_row=0):
        for i in range(
            4
        ):  # range is 4 because 2x4 has 4 AND gates put on on top of each other
            r = row_list[start_row + i]
            r.place(self.and_gates[i])
            if i < len(self.invs):
                r.place(self.invs[i])

        return start_row + 4


class Decoder5x32(Placeable):
    def __init__(self, instances):
        raw_d2x4 = []

        def process_d2x4_element(instance):
            raw_d2x4.append(instance)

        raw_d3x8 = {}

        def process_d3x8_element(instance, decoder):
            raw_d3x8[decoder] = raw_d3x8.get(decoder) or []
            raw_d3x8[decoder].append(instance)

        self.enbuf = None
        self.sieve(
            instances,
            [
                S(variable="tie"),
                S(variable="decoder2x4", custom_behavior=process_d2x4_element),
                S(
                    variable="decoders3x8",
                    groups=["decoder"],
                    custom_behavior=process_d3x8_element,
                ),
            ],
        )

        self.dicts_to_lists()

        self.decoders3x8 = d2a({k: Decoder3x8(v) for k, v in raw_d3x8.items()})
        self.decoder2x4 = Decoder2x4(raw_d2x4)

    def place(self, row_list, start_row=0, decoder2x4_start_row=0, flip=False):
        r = row_list[start_row]
        r.place(self.tie)

        if flip:
            self.decoder2x4.place(row_list, decoder2x4_start_row)
            for idx in range(len(self.decoders3x8)):
                self.decoders3x8[idx].place(row_list, idx * 8)
            # Row.fill_rows(row_list, start_row, current_row)

        else:
            for idx in range(len(self.decoders3x8)):
                self.decoders3x8[idx].place(row_list, idx * 8)

            self.decoder2x4.place(row_list, decoder2x4_start_row)
            # Row.fill_rows(row_list, start_row, current_row)
        return start_row + 32  # 5x32 has 4 3x8 on top of each other and each is 8 rows
