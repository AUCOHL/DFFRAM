#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Write DFFRAM Liberty and SDF for an externally routed and extracted benchmark.
set -eu
if [ "$#" -ne 4 ]; then
    echo "usage: $0 WORDS ROUTED_DIR GDS_CHECK_DIR NEW_TIMING_DIR" >&2
    exit 2
fi
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
words=$1
route=$(CDPATH= cd -- "$2" && pwd)
gds_checks=$(CDPATH= cd -- "$3" && pwd)
mkdir "$4"
cd "$4"
for dir in librelane_plugin_dffram models platforms; do ln -s "$repo/$dir" "$dir"; done
python3 - "$route" "$gds_checks" <<'PY'
import json
import sys
from pathlib import Path

route, checks = map(Path, sys.argv[1:])
state = json.loads((checks / "state.json").read_text())
views = {"def": route / "ram.def", "nl": route / "ram.v", "sdc": route / "ram.sdc",
         "odb": checks / "ram.odb", "pnl": checks / "ram.pnl.v"}
spefs = {f"{rc}_*": route / "measured" / f"{rc}.spef" for rc in ("nom", "min", "max")}
for path in (*views.values(), *spefs.values()):
    if not path.is_file() or path.stat().st_size == 0:
        sys.exit(f"Missing benchmark input: {path}")
state.update({key: str(path) for key, path in views.items()})
state["spef"] = {key: str(path) for key, path in spefs.items()}
Path("state.json").write_text(json.dumps(state))
PY
python3 "$repo/dffram.py" --manual-pdk --pdk-root "${PDK_ROOT:?set PDK_ROOT}" \
    -p sky130A -s sky130_fd_sc_hd -v 1RW1R --latch --banked-dual-read \
    --with-initial-state "$PWD/state.json" --from OpenROAD.STAPostPNR \
    --to OpenROAD.STAPostPNR --run-tag models -c RT_MAX_LAYER=met4 -j 1 "${words}x32"
