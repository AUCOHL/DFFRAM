# SPDX-License-Identifier: Apache-2.0
"""Check single-cell and composite bit muxes with OpenROAD's Python bindings."""

import sys
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "librelane_plugin_dffram/scripts/odbpy"),
)
from placeram.common_data import Mux, Row  # noqa: E402
from placeram.word_rows import control_column  # noqa: E402


def check_mux(with_diodes):
    prefix = r"Do0MUX.M\[0\]."
    names = [r"MUX\[0\]", r"MUX\[1\].u_lo", r"MUX\[1\].u_hi", r"MUX\[1\].u_out"]
    if with_diodes:
        names.extend(r"DIODE_A0MUX\[%d\]" % bit for bit in range(2))
    cells = [Mock() for _ in names]
    for cell, name in zip(cells, names):
        cell.getName.return_value = prefix + name
    rows = [Mock(), Mock()]
    rows[0].x = rows[1].x = 0
    with patch.object(Row, "fill_rows"):
        Mux(cells, balance_rows=with_diodes).place(rows)
    placed = [call.args[0] for row in rows for call in row.place.call_args_list]
    assert len(placed) == len(cells) and set(placed) == set(cells), names


check_mux(with_diodes=False)
check_mux(with_diodes=True)


# The IHP port numbers receiver diodes within the byte; SKY130 uses full-bus indices.
for diode_index in (1, 9):
    diode = Mock()
    diode.getName.return_value = rf"Do0MUX.M\[1\].DIODE_A0MUX\[{diode_index}\]"
    assert control_column(diode, byte_count=4) == ("bit", 9)
