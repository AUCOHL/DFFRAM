#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run with the LibreLane compiler and its OpenROAD on PATH.
set -eu
if [ "$#" -ne 4 ]; then
    echo "usage: $0 WORDS ROUTED_DIR POST_PDN_DIR NEW_SIGNOFF_DIR" >&2
    exit 2
fi
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
words=$1
top=RAM${words}_1RW1R
route=$(CDPATH= cd -- "$2" && pwd)
pdn=$(CDPATH= cd -- "$3" && pwd)
mkdir "$4"
cd "$4"
export PDK_ROOT=${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}
export ROUTED_DEF=$route/ram.def
for dir in librelane_plugin_dffram models platforms; do ln -s "$repo/$dir" "$dir"; done
# Reload the physical DEF with LibreLane's OpenROAD. Its OpenDB version can
# differ from the one used for the common detailed-routing comparison.
cat > convert.tcl <<'TCL'
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef
read_def $::env(ROUTED_DEF)
write_db ram.odb
write_verilog -include_pwr_gnd ram.pnl.v
TCL
openroad -no_init -exit convert.tcl > convert.log 2>&1
python3 - "$top" "$route" "$pdn" <<'PY'
import json
import sys
from pathlib import Path

top, route, pdn = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
placed = json.loads((pdn / "state_out.json").read_text())["metrics"]
state = {
    "def": str(route / "ram.def"),
    "nl": str(route / "ram.v"),
    "odb": str(Path("ram.odb").resolve()),
    "pnl": str(Path("ram.pnl.v").resolve()),
    "sdc": str(pdn / f"{top}.sdc"),
    "metrics": {k: placed[k] for k in ("design__die__bbox", "design__core__bbox")},
}
Path("state.json").write_text(json.dumps(state))
PY
python3 "$repo/dffram.py" --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A \
    -s sky130_fd_sc_hd -v 1RW1R --latch --banked-dual-read \
    --from Magic.StreamOut --with-initial-state "$PWD/state.json" --run-tag signoff \
    -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 "${words}x32"
