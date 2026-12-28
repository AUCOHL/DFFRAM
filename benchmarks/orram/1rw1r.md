# SKY130 HD 1RW1R benchmarks with 32-bit words

See [local read trees](./local-read/README.md) for the signoff-clean SKY130 HD 1RW1R layouts, downloadable views and nine-corner comparisons. The measurements below cover the earlier circuits.

Updated 12 December 2026. These are post-layout measurements of 512-byte
(128 × 32) and 1 KiB (256 × 32) macros. Both DFFRAM ports return the
word sampled on the rising edge. Each port has an independent enable
and port 0 has four byte write enables. The primary ORRAM comparison
includes the same registered-read interface in the routed macro.

The receiver-directed diode experiments cleared all foundry antenna flags on both
sizes. Their worst ratios were 0.993325× at 512 bytes and 0.963× at 1 KiB.
The tables below retain the original routed baselines. [Repaired layouts, PPA and verification](./receiver-diodes.md)

## Routed power, performance and area

![Percent reductions in routed die area, typical setup-limited period and workload power for 128 × 32 and 256 × 32 DFFRAM versus registered ORRAM](./1rw1r-ppa.png)

| Words × bits | Macro | Area, µm² | Bits/mm² | TT setup period, ns | Worst setup period, ns | Worst hold slack at 16.5 ns, ns | TT power, mW |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | DFFRAM banked (met4) | 149,611 | 27,378 | 11.224 | 15.123 | +1.512 | 3.858 |
| 128 × 32 | ORRAM registered | 185,265 | 22,109 | 11.875 | 19.635 | −0.612 | 4.264 |
| 128 × 32 | ORRAM native, async | 179,735 | 22,789 | 16.092 | 23.355 | +0.335 | 3.893 |
| 256 × 32 | DFFRAM banked (met4) | 306,244 | 26,750 | 11.790 | 16.363 | +1.884 | 7.012 |
| 256 × 32 | ORRAM registered | 365,513 | 22,412 | 17.774 | 30.758 | −1.498 | 8.449 |
| 256 × 32 | ORRAM native, async | 359,933 | 22,760 | 22.363 | 34.262 | −0.049 | 7.999 |

Area is the full routed LEF outline, including halo and interface cells.
Density is stored bits divided by this area. Power is the estimated total
for the same checked 512-cycle workload at a 16.5 ns clock. The setup period
comes from changing the propagated clock while keeping the I/O delays fixed.
Each worst-case column takes its own worst value across nine PVT/RC combinations.
A negative hold slack persists independently of the setup-limited period.
[Per-design power, area, verification and view hashes](./1rw1r-results.csv) · [All extracted timing corners](./1rw1r-timing.csv)

At 128 × 32 DFFRAM uses **19.2% less die area** and **9.5% less workload power**, with a **5.5% shorter typical setup-limited period** than registered ORRAM. At 256 × 32 DFFRAM uses **16.2% less die area** and **17.0% less workload power**, with a **33.7% shorter typical setup-limited period** than registered ORRAM.

The 128-word DFFRAM gate-enable path uses half a cycle. The registered ORRAM read path uses a full cycle. A single fixed-period setup slack therefore ranks them differently from the measured period sweep. [Timing path and sweep](./sta_from_spef.tcl)

At 128 words registered ORRAM has a shorter setup-only period at all three fast-Liberty corners. Its hold slack at those periods ranges from −0.612 to −0.068 ns. DFFRAM has the shorter setup period in the other six corners at 128 words and in all nine at 256. DFFRAM meets setup and hold at the 16.5 ns target in all nine corners at both sizes.

## Verification

| Words × bits | Macro | Routed-gate simulation | All nets routed | Router / reopened DRC | Magic DRC / KLayout XOR / LVS errors | Antenna nets / pins |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 128 × 32 | DFFRAM banked (met4) | Directed + workload | Pass | 0 / 0 | 0 / 0 / 0 | 31 / 51 |
| 128 × 32 | ORRAM registered | Directed + workload | Pass | 0 / 0 | — | 2 / 2 |
| 128 × 32 | ORRAM native, async | Workload | Pass | 0 / 0 | — | 3 / 3 |
| 256 × 32 | DFFRAM banked (met4) | Directed + workload | Pass | 0 / 0 | 0 / 0 / 0 | 87 / 121 |
| 256 × 32 | ORRAM registered | Directed + workload | Pass | 0 / 0 | — | 6 / 6 |
| 256 × 32 | ORRAM native, async | Workload | Pass | 0 / 0 | — | 10 / 14 |

For DFFRAM the structural latch **and** flip-flop RTL passed at both sizes.
OpenROAD checked the legality of the placed SKY130 latch implementation,
the exact word rows and all 32 storage bits in each word. The placed and
final routed latch netlists passed the same directed regression. It visits
every address, checks all four enable combinations and byte masks during a
peer read, and changes each address bit between clock edges. The power test
then initializes every word and checks 896 reads during 512 measured cycles
with 128 masked writes. Read data on port 0 during a write and same-address
read/write collisions are outside this comparison. The directed simulation
uses unit-delay functional cells. Timing is measured separately using
extracted parasitics. [Directed regression](../../verification/tests/dual_port_reads.v) · [Activity regression](./dual_port_activity.v)

### ORRAM gate-level verification

We generated native SKY130 HD 1RW1R gates with OpenROAD `93e80ffb10` and
simulated them with Icarus 12.0 and the functional cell models. The table
shows the placed-netlist workload at both depths. The test initialized every
address before cycle 0. On a masked write it checked the independent read
port at a different address.

| Storage latch | Column mux ratio | 128 × 32 | 256 × 32 |
| --- | ---: | --- | --- |
| Automatic (`dlxtn_1`) | 1 | Fail, returned write data | Fail, returned write data |
| Explicit positive-transparent (`dlxtp_1`) | 1 | Pass, 512 cycles | Pass, 512 cycles |
| Explicit positive-transparent (`dlxtp_1`) | 2 | Fail, unknown read bits | Fail, unknown read bits |
| Explicit positive-transparent (`dlxtp_1`) | 4 | Fail, unknown read bits | Fail, unknown read bits |

At 128 words, a masked write to address 37 drove `f7358c98`. The
automatic-latch netlist returned that value from address 14, which held
`c11ad33b`. At 256 words, a masked write to address 62 drove `6fa2ea31`.
Address 24 returned it in place of `0ec7ff2e`. The unselected word clock
stays low, leaving a negative-transparent storage latch open. The
128-word automatic-latch netlist reproduced the error after detailed routing.
[Storage and clock connections](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.cpp#L151)

The routed PPA comparison uses the positive-transparent latch with mux 1.
Both native and registered ORRAM passed 896 read checks over 512 cycles
at each depth. Both registered macros also passed the directed two-port
regression. The CSV records the netlist stage and SHA-256 for each measured
case, with addresses, mask, input and observed read data for failures.
[ORRAM gate results (CSV)](./1rw1r-orram-gates.csv) · [Routed PPA and verification](./1rw1r-results.csv)

To reproduce one placed-netlist case, set `PDK_ROOT` to the directory
containing `sky130A` and use the pinned OpenROAD and Icarus tools.
The script returns the simulator exit status. These examples reproduce the
256-word retention failure and the passing reference, respectively.

```sh
sh benchmarks/orram/check_orram_gates.sh 256 1 auto     compare-256/auto-mux1
sh benchmarks/orram/check_orram_gates.sh 256 1 positive compare-256/positive-mux1
```

Use `128` for the 512-byte macro and `2` or `4` for the other mux ratios.
[Placed-netlist reproducer](./check_orram_gates.sh)

### Routed layout checks

The independent routing DRC reopens the saved OpenDB. Magic DRC runs on
the streamed layout, KLayout XOR compares the two independently streamed
GDS layouts, and Netgen compares the extracted layout with power-aware
gate Verilog. Antenna is a separate process check. The CSV includes its
pin counts as well as the net counts. The compressed files contain the
exact DFFRAM routed netlists used in simulation and STA.
[128 × 32 routed Verilog](./verified-netlists/RAM128_1RW1R.v.gz) · [256 × 32 routed Verilog](./verified-netlists/RAM256_1RW1R.v.gz)

Both DFFRAM rows use a met4 ceiling, reserving met5 for the parent. The supplementary CSV includes the earlier comparison that allowed met5. Its faster 256-word route used two met5 segments totaling 37 µm. Both metal budgets produced identical gate netlists. The siPath plugin checks the actual routed DEF before it accepts a wider-budget route as an embedded child. [siPath plugin and embedded routing limit](https://github.com/shalan/sipath/pull/216)

The siPath plugin imported the exact met4 ODB, netlist and SDC from each
comparison run and counted 4,096 and 8,192 storage cells. A separate siPath
signoff used KLayout DRC and Netgen LVS with the standard required checks.
The antenna and electrical results keep both macros outside full signoff.
The dedicated PPA comparison above uses the common benchmark SDC.
[Independent siPath signoff results](./1rw1r-sipath-checks.csv)

| Words × bits | siPath KLayout DRC | Netgen LVS | Antenna | Max slew | Max capacitance | Max fanout |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 128 × 32 | 0 | Match | 31 | 9,676 | 8,434 | 385 |
| 256 × 32 | 0 | Match | 87 | 20,013 | 16,936 | 770 |

In a separate 128-word placement trial, 23 metal jumpers reduced estimated
global-routing antenna violations from 12 to 3. Adding protection diodes with
the native router reached 98.7% utilization and left overlapping cells.
The following placement experiment reserves diode sites before routing.

### Placing antenna diodes beside their receivers

We added one SKY130 HD `diode_2` to each of the four write-enable inputs
and the read-enable input of each 128-word bank. The generated structural
netlist connects each diode to the buffer’s input. The placer reserves
two sites and places the diode immediately beside that buffer before
inserting fillers. On the 256-word macro it also moves the 14 existing
read-address diodes beside their receivers. The two diodes on `A1[5]`
were each 82.52 µm from their receiver by cell-origin Manhattan distance.
After pairing, their cells abut and their origins are 0.92 µm apart.

| Words × bits | New / relocated diodes | Violating nets, before → after | Violating pins, before → after | Worst multiple of limit | TT setup period, ns | TT workload power, mW |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | 5 / 0 | 31 → 27 | 51 → 41 | 4.820 → 3.382 | 11.224 → 11.131 | 3.858 → 3.883 |
| 256 × 32 | 10 / 14 | 87 → 76 | 121 → 104 | 7.016 → 5.802 | 11.790 → 11.968 | 7.012 → 7.001 |

All five targeted control nets cleared at 128 words. The worst one,
`WE0[0]`, went from 4.820× to 0.250× its applicable limit. At 256 words
`A1[5]` fell from 7.016× to 0.167× and all four write-enable inputs
cleared. The remaining worst case is the top-level `EN1` receiver at
`DEC1.AND0/B`, which is on a separate net from the per-bank enables.
The full reroute cleared 21 prior net violations and introduced 17 others
at 128 words. At 256 words those counts were 68 and 57.

Length helps identify candidates. On the original 128-word route `WE0[0]`
ranked 359th of 6,526 nets by total detailed-route length (360.55 µm).
In each baseline, 15 of the 100 longest nets violated antenna rules.
At 256 words, 57 of the 87 violating nets already had at least one
connected diode. The CSV ranks each failing net by its worst measured
ratio divided by its applicable limit. It includes the receiving pin,
layer, wire length, length rank and number of attached diodes.
[Per-net antenna and wire-length results](./1rw1r-antenna.csv) · [SKY130 antenna rules](https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html)

Both trial macros completed met4 detailed routing and the reopened routing
DRC with zero violations. The 128-word die dimensions stayed at 376.74 ×
397.12 µm. The 256-word die narrowed from 388.24 to 387.32 µm at the same
788.80 µm height. Both trial layouts had zero Magic DRC errors, zero
KLayout stream-out XOR differences and matching Netgen LVS. Latch and
flip-flop RTL, placed gates and both exact routed netlists passed the
directed test. Both routed netlists passed the same 512-cycle workload.

The 128-word trial meets setup and hold at 16.5 ns in all nine corners.
The 256-word trial has −0.155 ns setup slack at slow silicon and maximum
RC, on the path from `A0[7]` to a word-clock gate. Its setup-limited
period there is 16.813 ns. The original 256-word layout has +0.071 ns
setup margin in that corner. The published timing models and main ORRAM
comparison use the original layouts. [All trial and baseline corners](./1rw1r-timing.csv)

To reproduce the trial, apply the patch to the benchmark revision in a
separate checkout and run the met4 measurement commands below. OpenROAD’s
`check_antennas -net <name> -verbose` reports ratios on passing nets as
well. `report_wire_length -net {*} -detailed_route -file wires.rpt` records
the per-net lengths from the reopened database.
[Experimental placement patch](./diode-pairs.patch) · [Benchmark revision](https://github.com/shalan/DFFRAM/commit/6d72999f9e4e30103c904459d382ad91a6c5051d)

The follow-up measures receiver placement at additional bank-control pins and compares the remaining violations against the native and registered ORRAM routes. [Receiver-diode results and examples](./receiver-diodes.md)

## Macro timing views

DFFRAM’s LibreLane `OpenROAD.STAPostPNR` step generated nine Liberty files
and nine SDF files for each embedded benchmark, using the exact routed gate
netlist, producer SDC and extracted SPEFs. The Liberty files describe a
single hard macro at each of three process corners and three interconnect
corners. They contain setup, hold and clock-to-output arcs. We linked all
18 models, one at a time, into a parent with the matching macro LEF and
checked address setup and clock-to-output paths on both ports.
[DFFRAM flow](../../librelane_plugin_dffram/flows.py)

Each archive contains nine Liberty files and a manifest with the source
revisions and SHA-256 hashes of the routed inputs and models. The layouts
retain the signoff findings in the verification table.
[512 B Liberty models](./verified-timing/RAM128_1RW1R-liberty.zip) · [1 KiB Liberty models](./verified-timing/RAM256_1RW1R-liberty.zip)

The compiler supports 2048 × 32 (8 KiB) and 2048 × 64 (16 KiB). We
elaborated the banked dual-port RTL at both sizes and counted 65,536 and
131,072 storage latches, respectively. We also elaborated the 2048 × 64
single-port RTL. The largest dual-port macro with routed gate verification
in this benchmark is 256 × 32.
[Supported sizes](../../models/ram/config.yml) · [Single-port placement up to 2048 × 32](./x32.md#latch-depth-sweep)

## What changed in DFFRAM

The released hierarchical placer left 757 global overflow units at 128
words and 2,610 at 256. With the corrected dual-read circuit, the compact
byte-local placement brought those counts to zero and 55. Its respective
post-placement footprints were 477.48 × 353.60 µm and 479.78 × 701.76 µm.
Those early trials established the congestion baseline. The table above
uses the later banked layouts after detailed routing. [Credited port-wiring fix](https://github.com/AUCOHL/DFFRAM/pull/194)

`--banked-dual-read` shares a pair of read-register banks across 32
words. Each storage bit drives the two read buses through small inverting
tristates. A bank only toggles byte-write data when that byte is written.
The placer aligns shared circuits with their storage bit columns and
puts a control row between words 3 and 4 of every eight-word slice.
At 128 words, extracted STA identified the high-address decoder feeding
the word-clock gate as the limiting path. Stronger bank-select gates
and address buffers changed the typical setup-limited period from
12.255 to 11.185 ns with met5 available and the same die footprint.
Reserving met5 for the parent gave 11.224 ns. The CSV includes all three routes.

| Words × bits | Hierarchical die, µm | Compact byte-local die, µm | Global overflow, hierarchical / compact / banked |
| --- | --- | --- | ---: |
| 128 × 32 | 608.58 × 530.40 | 477.48 × 353.60 | 757 / 0 / 0 |
| 256 × 32 | 1,220.38 × 544.00 | 479.78 × 701.76 | 2,610 / 55 / 0 |

At 128 words the first detailed-routing pass on the hierarchical layout
reported 97,340 markers. The compact layout started at 62,872. The
banked circuits reached zero at both depths. To reproduce the compact
baseline, replace `--banked-dual-read` with `--word-rows byte
--compact-read-drivers` in the producer command. [Placer](../../librelane_plugin_dffram/scripts/odbpy/placeram/word_rows.py) · [Earlier banked implementation](https://github.com/shalan/DFFRAM/commit/b2b2ef7178937311fa031d15325fb852c27bd071)

## ORRAM reference

ORRAM is open source in OpenROAD. Its custom placer lays out storage in
regular rows, interleaves words by bit when column muxing is enabled,
and uses tristate read buses and a shared input latch stage. The paper
attributes its density advantage to placement regularity. The released
DFFRAM flow also calls its custom placer. Our placement experiments found
unused row space beside the control cells and congestion on the read buses.
[Released flow and placement measurements](./README.md#what-the-paper-compared)

The paper uses 64-bit words for its capacity sweep and gives no timing
or power values for these x32 dual-port cases. We generated both depths
from the native source with one read/write port, one dedicated read port,
eight-bit masking, latch storage and column mux 1.
[Paper, Section IV](https://arxiv.org/html/2607.12244v1#S4) · [Pinned ORRAM source](https://github.com/The-OpenROAD-Project/OpenROAD/tree/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram) · [Gate checks across storage and mux settings](#orram-gate-level-verification)

Native ORRAM has combinational reads and no port enables. For the
registered comparison, four additional physical rows contain 64 output
flip-flops, independent enables, write masking, clock buffers and well
taps. Placement, power routing, detailed routing, RC extraction and gate
verification all include those cells. The unmodified-interface ORRAM rows
above show the impact of this interface choice. [Registered construction](./registered_orram.tcl)

## Measurement and reproduction

OpenROAD `93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b` routed all
compared macros and extracted nominal, minimum and maximum RC with OpenRCX.
The SKY130A open_pdks revision is `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`.
Each RC model was combined with TT (25 °C, 1.80 V), SS (100 °C, 1.60 V)
and FF (−40 °C, 1.95 V). STA used a 0.25 ns uncertainty, 0.15 ns input
clock transition, fixed 3.3 ns input/output delays, an inv-2 input driver
and a 33.4 fF output load. Power uses typical PVT and nominal RC. The SPEF reports show complete
annotation on loaded drivers. The unannotated DFFRAM pins are unused high
outputs on tie cells, 32 at 128 words and 64 at 256. Both ORRAM references
have zero unannotated drivers.
[Common SDC](./dual_port.sdc) · [Clock sweep](./setup_period.tcl)

Power uses a zero-delay functional VCD with both ports active. A resolved
tristate bus transition charges its capacitance once. The measurement assigns
each observed transition to its enabled output driver and preserves bus
activity on receivers. The script records both the raw OpenSTA result and the
per-driver estimate. The table uses the latter. Switching glitches from
back-annotated delays and silicon measurements are outside this estimate.
[Power measurement](./measure_dual.sh) · [Per-driver accounting](./tristate_activity.py) · [OpenSTA switching power](https://github.com/The-OpenROAD-Project/OpenSTA/blob/master/power/Power.cc)

Set `PDK_ROOT` to the directory containing `sky130A`. Use LibreLane
2.4.2 for the DFFRAM placement. Use the pinned OpenROAD above for routing,
independent routing checks and measurement. The measured compiler image
is `ghcr.io/librelane/librelane@sha256:009feda0c9c40236e138edf85acaa79270e500352d21c950203489ed9a8c205d`.
The common OpenROAD image on arm64 is
`ghcr.io/shalan/sipath-tools@sha256:e4642a8bc01181582a44b0fc7de4622b51e4811a8c7f80c2df59d1900422ea31`.

```sh
repo=$PWD
export WORDS=128
top=RAM${WORDS}_1RW1R
out=$repo/compare-$WORDS
for style in 1 0; do
    make -C verification rtl-x32 VARIANT=1RW1R BANKED_DUAL_READ=1 WORDS="$WORDS" USE_LATCH="$style"
done
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    -v 1RW1R --latch --banked-dual-read --to OpenROAD.GeneratePDN --run-tag compare \
    -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 "${WORDS}x32"
pdn="$repo/build/sky130A-sky130_fd_sc_hd-latch/$top/runs/compare/10-openroad-generatepdn"
mkdir -p "$out/dffram" "$out/orram" "$out/registered-orram"
(cd "$out/dffram" && ROUTE_MAX_LAYER=met4 PLACED_DEF="$pdn/$top.def" SDC="$pdn/$top.sdc" \
    openroad -threads 6 -no_init -exit "$repo/benchmarks/orram/route_from_def.tcl")
(cd "$out/orram" && BITS=32 USE_LATCH=1 COLUMN_MUX=1 READ_PORTS=1 \
    ORRAM_STORAGE=sky130_fd_sc_hd__dlxtp_1 ROUTED_LEF=ram.lef ROUTED_PREFIX=ram \
    openroad -threads 3 -no_init -exit "$repo/benchmarks/orram/outline.tcl")
(cd "$out/registered-orram" && openroad -threads 2 -no_init -exit \
    "$repo/benchmarks/orram/registered_orram.tcl")
for kind in dffram orram registered-orram; do
    (cd "$out/$kind" && ROUTED_ODB="$out/$kind/ram.odb" openroad -no_init -exit \
        "$repo/benchmarks/orram/check_dual_route.tcl")
    sh benchmarks/orram/measure_dual.sh "$kind" "$WORDS" "$out/$kind" "$out/$kind/measured"
done
# Run in the LibreLane environment with the same directories mounted.
sh benchmarks/orram/signoff_dual.sh "$WORDS" "$out/dffram" "$pdn" "$out/gds-checks"
sh benchmarks/orram/timing_views.sh "$WORDS" "$out/dffram" "$out/gds-checks" "$out/timing-views"
```

To load the exact common-router output with the siPath plugin, use the
producer run directory as its first argument.

```sh
sipath-dffram import "$(dirname "$pdn")" --routed-dir "$out/dffram" > "$out/child.yaml"
sipath run "$out/child.yaml" "$out/sipath-child"
```

For the independent Netgen signoff in the verification table, select
`lvs_netgen` in the child’s signoff step. The plugin documentation gives
the exact check and requirement lists used.
[siPath child signoff configuration](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md#dual-port-signoff)

Set `WORDS=256` to reproduce the 1 KiB macro. To run the directed gate
test directly on a published netlist, unpack it and pass its absolute
path to `make -C verification gate-level VARIANT=1RW1R WORDS=128 GATE_NETLIST=...`
with the corresponding word count.
