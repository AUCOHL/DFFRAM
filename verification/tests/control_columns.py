# SPDX-License-Identifier: Apache-2.0
"""A missing control on a later port must not duplicate an earlier control."""

import sys
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "librelane_plugin_dffram/scripts/odbpy"),
)
from placeram.data import LRPlaceable, Row  # noqa: E402

for pack in (False, True):
    placer = LRPlaceable(pack_control_columns=pack)
    placer.enables = ["enable0", "enable1"]
    placer.decoders = [["decode0", "decode1"]]
    rows = [Mock() for _ in range(8)]
    with patch.object(Row, "fill_rows"):
        placer.lrplace(
            rows, 0, 4, ["clock"], ["enables", "decoders"], lambda start: start + 4
        )
    cells = [call.args[0] for row in rows for call in row.place.call_args_list]
    assert sorted(cells) == ["clock", "decode0", "decode1", "enable0", "enable1"]
