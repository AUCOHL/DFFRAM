# SKY130 HD 1RW1R benchmarks

Updated 12 December 2026. Both macros have 32-bit words, four byte-write
enables, one read/write port and an independent read port. 128 words store
512 bytes and 256 words store 1 KiB. DFFRAM samples both read outputs on
the rising edge. The disabled port reads zero.

## Banked dual-read layout

`--banked-dual-read` shares each port's output registers across 32 words.
It holds inactive write-data buses constant, gates the write clock by slice
and word, and drives each word's two read selects independently. Four
eight-word slices share each pair of 32-bit read buses. In the column
layout, a row between words 3 and 4 of each eight-word slice holds the
shared circuits. The placer aligns their inputs with the storage bits
and keeps word-wide controls beside the word drivers.

| Words × bits | Full die, µm | Die area, µm² | Bits/mm² | Global overflow | Global wirelength, µm | Latch / DFF RTL | Placement / placed-gate test | Detailed route |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 128 × 32 | 376.74 × 397.12 | 149,611 | 27,378 | 0 | 585,389 | Pass / pass | Pass / pass | Connected, 0 violations |
| 256 × 32 | 388.24 × 788.80 | 306,244 | 26,750 | 0 | 1,245,401 | Pass / pass | Pass / pass | In progress |

The wirelengths above come from global routing in OpenROAD `93e80ffb10`.
The production CLI reproduced the measured post-PDN DEF and netlist
byte-for-byte at both sizes. The 128-word routed abstract confirms the
dimensions. Its saved database passed an independent routing DRC and
connectivity check. Both tests on the routed netlist passed. The separate
antenna check found 38 nets and 58 pins. Detailed routing continues at 256 words.

## Placement and verification

The byte-local placer keeps one logical word per physical row and places
the second port's enable buffers and tie cells beside their byte. The
compact circuit inverts data once per bit in each 32-word bank. Two small
inverting tristates restore its polarity on the two independent read buses.
Both options are experimental. [Placer](../../librelane_plugin_dffram/scripts/odbpy/placeram/word_rows.py)

| Macro | Hierarchical die, µm | Byte-local compact die, µm | Compact bits/mm² | Global overflow, hierarchical → compact | Compact RTL, latch / DFF | Compact post-global gates |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 128 × 32 | 608.58 × 530.40 | 477.48 × 353.60 | 24,260 | 757 → 0 | Pass / pass | Pass |
| 256 × 32 | 1,220.38 × 544.00 | 479.78 × 701.76 | 24,331 | 2,610 → 55 | Pass / pass | Pass |

These figures use the full macro outline at global routing, including the
halo. Both layouts use the same SKY130 HD library, latch storage and four
byte write enables. LibreLane 2.4.2 used met1–met5, global routing adjustment
zero and the corrected dual-read design from PR #194. The global-overflow
column sums overflow across the routing grid. At 128 words the first detailed
routing iteration reported 62,872 markers for the compact placement and
97,340 for the hierarchical placement. The banked layout above used the
same halo and completed the 128-word detailed route.

The directed RTL regression writes and reads every address on both ports,
checks all four combinations of enables, applies all 16 byte masks during
peer reads, and changes each address bit between clock edges. Synthesized
and post-global latch gates passed both sizes on the hierarchical baseline.
The repository's earlier routed single-port checks are documented separately.
[Dual-port testbench](../../verification/tests/dual_port_reads.v) · [Single-port physical checks](./x32.md#physical-checks)

## ORRAM reference

The paper reports full-macro bit density for 64-bit words. It does not
publish timing or power for these dual-port configurations. We generated
a fresh ORRAM with OpenROAD `93e80ffb10`, one read/write port, one
dedicated read port, eight-bit masking and column mux 1.
[Paper, Table 1](https://arxiv.org/html/2607.12244v1#S4) · [Native generator](https://github.com/The-OpenROAD-Project/OpenROAD/tree/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram)

At 128 × 32 the automatic latch choice produced a 508.30 × 353.60 µm
macro with zero router violations. The gate simulation failed. On the
first masked write the other address should have returned `c11ad33b`;
both read ports returned the current input `f7358c98`. The generated
netlist drove the active-low `GATE_N` of `dlxtn_1` from the gated clock.
That clock stays low in unselected words, leaving their latches transparent.
Selecting the positive-transparent `dlxtp_1` through `-storage_cell`
corrected the 128-word routed reference. Mux ratios 2 and 4 with the same
latch also produced smaller outlines, but their placed gate netlists returned
unknown bits on the independent read port at both depths. Mux 1 passed
the 128-word test.
[Generator storage and clock wiring](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.cpp#L151)

Native ORRAM reads combinationally and has no per-port enable. A second
reference adds physical output registers, enable gating and write masking
so both generators can be compared at the same read latency. The benchmark
workload initializes every word before measuring 512 cycles with both ports
enabled, 128 masked writes and 896 reads. Every measured read is checked
against a reference array. [Activity bench](./dual_port_activity.v) · [Common timing constraints](./dual_port.sdc)

| 128 × 32 routed macro | Bits/mm² | Router violations | Routed gate verification | Typical setup / hold slack at 16.5 ns | Typical setup-limited period | Typical power |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| DFFRAM, banked 1RW1R | 27,378 | 0 | Directed + 512 cycles | +2.125 / +2.267 ns | 12.255 ns | 3.855 mW |
| ORRAM, registered outputs and independent enables | 22,109 | 0 | Directed + 512 cycles | +4.625 / +0.166 ns | 11.875 ns | 4.264 mW |
| Native ORRAM, asynchronous reads | 22,789 | 0 | 512 cycles | +0.414 / +0.908 ns | 16.092 ns | 3.893 mW |

At 128 words DFFRAM uses 19.2% less area and 9.6% less estimated power
than the registered ORRAM. The ORRAM setup-limited period is 0.380 ns
shorter at the typical corner. DFFRAM has 2.101 ns more hold slack at
the 16.5 ns target. The setup-period search keeps both I/O delays fixed
and checks slack after changing the clock at each step. [Clock sweep](./setup_period.tcl)

The registered reference includes four physical standard-cell rows for
the two output banks, enable gates, clock buffers and well taps. Both
measurements use OpenRCX nominal SPEF, SKY130 HD typical Liberty at 1.80 V
and 25 °C, a 16.5 ns propagated clock, 0.25 ns uncertainty, fixed 3.3 ns
I/O delays and a 33.4 fF output load. Each read bus charges once per
observed transition. The power script attributes the event to the enabled
tristate output and preserves the resolved VCD activity on receiver pins.
It reports both the raw OpenSTA estimate and the estimate with this
attribution. These are zero-delay workload estimates.
[Registered ORRAM construction](./registered_orram.tcl) · [Power measurement](./measure_dual.sh) · [Tristate accounting](./tristate_activity.py)

## Reproduce the compact layout and RTL check

```sh
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
  --latch -v 1RW1R --word-rows byte --compact-read-drivers \
  -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 --to OpenROAD.GlobalRouting 128x32
make -C verification rtl-x32 VARIANT=1RW1R WORDS=128 USE_LATCH=1 \
  X32_RTL_FLAGS=-DDFFRAM_COMPACT_READ PDK_ROOT="$PDK_ROOT"
```

Use `256x32` and `WORDS=256` for 1 KiB, and `USE_LATCH=0` for flip-flop
RTL. To simulate a specific exported netlist use `make -C verification
gate-level` with `VARIANT=1RW1R`, `WORDS`, `PDK_ROOT` and the absolute
`GATE_NETLIST` path.

## Reproduce the banked comparison

Use the same open_pdks SKY130A revision
`8afc8346a57fe1ab7934ba5a6056ea8b43078e71` for both generators. Run
the DFFRAM CLI with LibreLane 2.4.2 and use OpenROAD `93e80ffb10`
for the common router, extraction and timing analysis. The following
commands write the measured files under `$PWD/compare`.

```sh
repo=$PWD
export WORDS=128
top=RAM${WORDS}_1RW1R
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    -v 1RW1R --latch --banked-dual-read --to OpenROAD.GeneratePDN \
    --run-tag compare -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 "${WORDS}x32"
run="$repo/build/sky130A-sky130_fd_sc_hd-latch/$top/runs/compare/10-openroad-generatepdn"
mkdir -p compare/dffram compare/orram compare/registered-orram
(cd compare/dffram && PLACED_DEF="$run/$top.def" SDC="$run/$top.sdc" \
    openroad -threads 4 -no_init -exit "$repo/benchmarks/orram/route_from_def.tcl")
(cd compare/orram && BITS=32 USE_LATCH=1 COLUMN_MUX=1 READ_PORTS=1 \
    ORRAM_STORAGE=sky130_fd_sc_hd__dlxtp_1 ROUTED_LEF=ram.lef ROUTED_PREFIX=ram \
    openroad -threads 3 -no_init -exit "$repo/benchmarks/orram/outline.tcl")
(cd compare/registered-orram && openroad -threads 2 -no_init -exit \
    "$repo/benchmarks/orram/registered_orram.tcl")
for kind in dffram orram registered-orram; do
    sh benchmarks/orram/measure_dual.sh "$kind" "$WORDS" "compare/$kind" "compare/$kind/measured"
done
```

Use a separate output directory for the 256-word run. The measurement
script simulates routed gates, extracts nominal, minimum and maximum RC
models and measures all three Liberty corners against each extracted
model. Each results directory contains the test logs, a VCD, per-driver
transition counts and the timing and power reports.
