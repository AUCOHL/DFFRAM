#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run with the LibreLane compiler and its OpenROAD on PATH.
set -eu
if [ "$#" -ne 4 ]; then
    echo "usage: $0 WORDS ROUTED_DIR POST_PDN_DIR|- NEW_SIGNOFF_DIR" >&2
    exit 2
fi
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
words=$1
read_style=--banked-dual-read
if [ "${LOCAL_DUAL_READ:-0}" = 1 ]; then read_style=--local-dual-read; fi
top=RAM${words}_1RW1R
route=$(CDPATH= cd -- "$2" && pwd)
pdn=$3
if [ "$pdn" != - ]; then pdn=$(CDPATH= cd -- "$pdn" && pwd); fi
mkdir "$4"
cd "$4"
export PDK_ROOT=${PDK_ROOT:?set PDK_ROOT to the directory containing sky130A}
export ROUTED_DEF=$route/ram.def
export TOP=$top
for dir in librelane_plugin_dffram models platforms; do ln -s "$repo/$dir" "$dir"; done
# Reload the physical DEF with LibreLane's OpenROAD. Its OpenDB version can
# differ from the one used for the common detailed-routing comparison.
cat > convert.tcl <<'TCL'
set scl sky130_fd_sc_hd
set libdir [file join $::env(PDK_ROOT) sky130A libs.ref $scl]
read_lef $libdir/techlef/${scl}__nom.tlef
read_lef $libdir/lef/$scl.lef
read_def $::env(ROUTED_DEF)
set block [ord::get_db_block]
if {[$block getName] ne $::env(TOP)} { error "Unexpected top in $::env(ROUTED_DEF)" }
set boxes [open floorplan.tsv w]
foreach {key method} {design__die__bbox getDieArea design__core__bbox getCoreArea} {
    set rect [$block $method]
    set coords {}
    foreach corner {xMin yMin xMax yMax} { lappend coords [ord::dbu_to_microns [$rect $corner]] }
    puts $boxes "$key\t$coords"
}
close $boxes
write_db ram.odb
write_verilog -include_pwr_gnd ram.pnl.v
TCL
openroad -no_init -exit convert.tcl > convert.log 2>&1
python3 - "$top" "$route" "$pdn" <<'PY'
import json
import sys
from decimal import Decimal
from pathlib import Path

top, route, pdn = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
boxes = dict(line.split("\t") for line in Path("floorplan.tsv").read_text().splitlines())
sdc = route / "ram.sdc"
if pdn != "-":
    placed = json.loads((Path(pdn) / "state_out.json").read_text())["metrics"]
    for key, box in boxes.items():
        if list(map(Decimal, box.split())) != list(map(Decimal, placed[key].split())):
            raise ValueError(f"The routed DEF and post-PDN state disagree on {key}")
    sdc = Path(pdn) / f"{top}.sdc"
if not sdc.is_file():
    raise FileNotFoundError(sdc)
state = {
    "def": str(route / "ram.def"),
    "nl": str(route / "ram.v"),
    "odb": str(Path("ram.odb").resolve()),
    "pnl": str(Path("ram.pnl.v").resolve()),
    "sdc": str(sdc),
    "metrics": boxes,
}
Path("state.json").write_text(json.dumps(state))
PY
python3 "$repo/dffram.py" --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A \
    -s sky130_fd_sc_hd -v 1RW1R --latch "$read_style" \
    --from Magic.StreamOut --with-initial-state "$PWD/state.json" --run-tag signoff \
    -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 "${words}x32"
