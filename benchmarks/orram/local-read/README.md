# SKY130 HD local read trees for 1RW1R

## Verified post-layout macros

These are **latch-based, byte-write 1RW1R** hard macros. Each archive
includes its own siPath `macro.yaml`, GDS, LEF, DEF, SPICE, plain and
powered gates, SDC, three SPEFs, nine Liberty and nine SDF files, an
exact-route repair patch, checksums and a verification manifest.

| Download | Width × height (µm) | Bits/mm² | TT period (ns) | TT power (mW) | Worst setup / hold slack (ns) | Peak antenna / limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [128 × 32](./RAM128_1RW1R-views.tar.xz?raw=1) | 378.12 × 440.64 | 24,584 | 8.976 | 2.472 | +1.768 / +0.571 | 0.983825× |
| [256 × 32](./RAM256_1RW1R-views.tar.xz?raw=1) | 378.58 × 875.84 | 24,706 | 10.170 | 3.808 | +1.607 / +1.309 | 0.970375× |

Area, setup-limited period and estimated workload power beat the registered
ORRAM reference at **all nine matched PVT/RC corners** per published macro.
The table uses 1.80 V, 25 °C and nominal RC for period and power. Slack
uses the 16.5 ns producer constraint and the worst result across all nine
corners. [Per-corner comparison](./corners.csv) · [Verification and route hashes](./signoff.csv)

Each published layout passed the following checks.

- RTL, post-PDN gates and final routed gates passed both ports with all 16
  byte masks at every address. Both generators passed the separate
  512-cycle comparison with 128 writes and 896 checked reads.
- The reopened DEF passed routing connectivity, independent routing DRC
  and the nominal antenna limit. Magic and KLayout DRC, KLayout density,
  stream-out XOR, Netgen LVS and KLayout LVS reported no errors.
- siPath passed child signoff with no electrical, setup or hold violations.
  All nine Liberty models linked, and OpenSTA read back all SDF cell delays,
  interconnect delays and timing checks. A test parent placed the macro
  without a signoff override. Run top-level signoff after integration.

## Circuit and placement

Each byte has a gated write clock. A write driver feeds eight latches in
one slice, down from 32 loads in the earlier banked circuit. The two read
ports share storage. Each port has its own one-hot decode, pairwise AOI
gates and a NAND reduction over eight rows. Four slices feed a 32-word
bank. The bank outputs feed registered read ports. Disabling either port
samples zero on that port. The circuit has no internal tristate bus.

The placer interleaves the two read trees with storage, aligns byte
columns and puts shared logic in two central rows per slice. The 128-word
layout balances decode time with a delay cell on each bank's write-clock
branch. The 256-word layout repeats the input buses and write clock at
each 128-word half to limit wire load. The compiler predicts long
connections from the hierarchy, reserves adjacent diode sites and limits
the total receiver count on each protected net to ten.
[Cell-level RTL](../../../platforms/sky130A/sky130_fd_sc_hd/local_dual_read.v) ·
[Placer](../../../librelane_plugin_dffram/scripts/odbpy/placeram/local_read.py)

## Use the published views

From the repository root, select a published depth and verify the bundle.
The extracted directory itself is the siPath `views` path. Keep its
`macro.yaml` together with the files it references.

```sh
set -eu
words=128
top=RAM${words}_1RW1R
bench="$PWD/benchmarks/orram"
(
    cd "$bench/local-read"
    shasum -a 256 -c SHA256SUMS
)
tar -xJf "$bench/local-read/$top-views.tar.xz"
views="$PWD/$top"
(cd "$views" && shasum -a 256 -c SHA256SUMS)
```

Instantiate `RAM128_1RW1R` as `u_ram` in the parent. Use the corresponding
module and address width for the selected depth. Both ports sample on
the rising edge of `CLK`. The supply pins are `VPWR` and `VGND`. For a
parent with enough space around the macro, the binding looks like this.

```yaml
macros:
  - inst: u_ram
    views: ./RAM128_1RW1R
    location: [80, 80]
```

To simulate the exact distributed netlist, export `PDK_ROOT` and run

```sh
make -C verification gate-level VARIANT=1RW1R LOCAL_DUAL_READ=1 WORDS="$words" \
    GATE_NETLIST="$views/nl/$top.nl.v"
```

## Reproduce the layout

Use SKY130A HD with open_pdks `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`.
Run from the repository root with `PDK_ROOT` pointing to the directory
containing `sky130A`. Use LibreLane 2.4.2 for synthesis, placement and
the power grid. Repeat with `words=256` for 1 KiB.

```sh
set -eu
words=128
top=RAM${words}_1RW1R
bench="$PWD/benchmarks/orram"
work="$PWD/local-$words"
mkdir "$work"
make -C verification rtl-x32 VARIANT=1RW1R LOCAL_DUAL_READ=1 WORDS="$words"
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    -v 1RW1R --latch --local-dual-read --to OpenROAD.GeneratePDN \
    --skip OpenROAD.STAPrePNR -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 \
    --run-tag local-read "${words}x32"
make -C verification gate-level VARIANT=1RW1R LOCAL_DUAL_READ=1 WORDS="$words" \
    GATE_NETLIST="$PWD/products/$top/nl/$top.nl.v"
```

Use the comparison build of OpenROAD (`93e80ffb10`) for both generators.
The routing step sets a met4 ceiling for signals and clocks, leaving
met5 for the parent. Check the final wires after every route. If a wire
needs repair, use the [antenna repair procedure](../receiver-diodes.md#checking-and-repairing-the-remaining-wires)
with `--multiple 1 --max-layer met4`. Reopen any modified DEF before
using it for extraction or simulation.

```sh
export PLACED_DEF="$PWD/products/$top/def/$top.def"
export SDC="$PWD/products/$top/sdc/$top.sdc"
(
    cd "$work"
    threads=5
    if [ "$words" = 256 ]; then threads=9; fi
    ROUTE_MAX_LAYER=met4 openroad -threads "$threads" -no_init -exit \
        "$bench/route_from_def.tcl" > route.log
    ROUTED_ODB="$PWD/ram.odb" openroad -no_init -exit \
        "$bench/check_dual_route.tcl" > independent.log
)
```

### Replay the final wire repairs

The compiler generates the circuit, placement and receiver diodes.
Signoff covers the **specific repaired routes** in the archives. The
independent check above can stop on local interconnect markers after
the router reports zero violations. Inspect the saved reports before
proceeding. Both detailed routes initially reported zero violations.
The independent check and parasitic extraction identified the following
repairs. Both final DEFs preserve their respective original gate netlists.

- **128 words.** We moved five contacts on AOI outputs away from narrow li1
  pin edges, adjusted a neighboring met2 connection for spacing and added
  19 short antenna jumps followed by two more. This cleared five li1
  markers and 19 antenna nets.
- **256 words.** We moved three contacts off the same pin edges, closed a
  met1 spacing notch and added 22 short jumps in three passes to clear
  17 antenna nets. The SS/max-RC check still found two slew violations
  on the same read net. Rerouting that connection and its neighboring
  select wire shortened `BANK[4].SLICE[3].BIT[17].PORT[1].pair_n[3]`
  from 77.04 to 53.56 µm. Its extracted net capacitance fell from
  17.06 to 12.60 fF. Both pins then met the 0.75 ns transition limit.
  The adjacent select wire grew from 88.90 to 107.03 µm and remained
  within the electrical limits.

For an identical raw DEF, the patch in the extracted bundle replays
the final wire edits. Check the input hash first. If it differs, use
the archived layout or re-evaluate the actual markers on your own run.

```sh
set -eu
(cd "$work" && shasum -a 256 -c "$views/repair/before.sha256")
route="$work/repaired"
mkdir "$route"
patch -s -F0 -o "$route/ram.def" "$work/ram.def" "$views/repair/ram.def.patch"
cmp "$route/ram.def" "$views/def/$top.def"
cp "$work/ram.sdc" "$route/ram.sdc"
```

## Check a finished route

To start directly from a downloaded macro, run the extraction commands
under [Use the published views](#use-the-published-views), then run

```sh
route="$PWD/check-$words"
mkdir "$route"
cp "$views/def/$top.def" "$route/ram.def"
cp "$views/sdc/$top.sdc" "$route/ram.sdc"
```

For either starting point, reopen the DEF and regenerate the gate netlist.
The extended regression exercises all 16 masks at every address. The power
workload stays separate so both generators see identical transactions.

```sh
(
    cd "$route"
    SDC="$PWD/ram.sdc" openroad -no_init -exit "$bench/reopen_receiver_def.tcl"
    ROUTED_ODB="$PWD/ram.odb" openroad -no_init -exit \
        "$bench/check_dual_route.tcl" > independent.log
    python3 "$bench/antenna_report.py" . --max-multiple 1
)
make -C verification gate-level VARIANT=1RW1R LOCAL_DUAL_READ=1 WORDS="$words" \
    GATE_NETLIST="$route/ram.v"
POWER_ALL_CORNERS=1 sh "$bench/measure_dual.sh" dffram-local "$words" \
    "$route" "$route/measured"
python3 "$bench/local-read/compare.py" "$words" "$route" > "$route/corners.csv"
```

The comparison exits unsuccessfully if a corner misses setup, hold,
a producer electrical limit or a PPA target. It also requires complete
SPEF annotation and gate-level activity coverage on the local read trees. It uses the registered rows
of [the ORRAM power and timing data](../receiver-power.csv) and
[the routed area table](../receiver-diodes.csv). The common SDC holds
input and output delays at 3.3 ns during period sweeps. Both outputs see
33.4 fF. The 16.5 ns activity run uses the same 512-cycle stimulus on
both routed designs. The ORRAM power calculation assigns activity to
selected tristate drivers. Every new DFFRAM read net has one driver, so
the gate-level VCD directly supplies its switching activity. These are
activity-based estimates from functional gate simulation. They do not
model every glitch or measure silicon current. The production SDC adds
limits of 0.75 ns transition, 0.20 pF capacitance and ten loads per net.
Signoff keeps the 16.5 ns clock and all three limits in place.

### Recheck the registered ORRAM reference

The baseline uses positive-transparent storage, column mux 1 and physical
registers and enables on both read ports. Its area includes that logic.
The reference passed both the directed gate test and the activity test.
The stored DEF and gate hashes in [the reference table](../receiver-diodes.csv)
identify the layouts used here. Re-extraction of those layouts reproduced
the published setup periods and activity-based totals in all 18 cases.
The period column is setup-limited. ORRAM has hold failures at some fast
corners, as recorded in [the reference data](../receiver-power.csv).

To route the reference again with the comparison build of OpenROAD,
use an empty directory. Check the hashes before comparing to saved data.
Use the last power total, after selected-driver activity is applied.

```sh
ref="$PWD/registered-orram-$words"
mkdir "$ref"
(
    cd "$ref"
    WORDS="$words" openroad -threads 2 -no_init -exit "$bench/registered_orram.tcl"
    shasum -a 256 ram.v ram.def
)
POWER_ALL_CORNERS=1 sh "$bench/measure_dual.sh" registered-orram "$words" \
    "$ref" "$ref/measured"
```

### Run physical signoff and write timing models

Run the physical checks in LibreLane. Use standalone OpenSTA 3.1.0 to
write the Liberty and SDF views from the routed gates, producer SDC and
extracted SPEFs. The SDF check requires full cell-delay, interconnect and
timing-check annotation.

```sh
LOCAL_DUAL_READ=1 sh "$bench/signoff_dual.sh" "$words" "$route" - "$route/physical"
sh "$bench/local-read/views.sh" "$words" "$route" "$route/models"
```

Run siPath with the [DFFRAM plugin](https://github.com/shalan/sipath/tree/2744d1d7eb3b54e5f34960e98c61d92ca9dacfbc/plugins/dffram)
installed. Use the configuration that matches the die and the reopened
`ram.odb`, `ram.v` and `ram.sdc`. The child flow runs extraction, layout
and electrical checks. Its score applies to the standalone child.

```sh
cp "$bench/local-read/$top.yaml" "$route/child.yaml"
python3 -m sipath run "$route/child.yaml" "$route/signoff"
```
