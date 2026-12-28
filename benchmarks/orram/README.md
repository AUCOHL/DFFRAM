# DFFRAM and ORRAM on SKY130

See [local read trees](./local-read/README.md) for the signoff-clean SKY130 HD 1RW1R layouts, downloadable views and nine-corner comparisons. The measurements below cover the earlier circuits.

For **1RW1R with 32-bit words**, the original embedded 128 × 32 and 256 × 32 DFFRAMs
completed detailed routing through met4 with zero violations. Both routed
netlists passed the dual-read tests. At 1 KiB the DFFRAM used 16.2% less die
area and 17.0% less estimated workload power than registered ORRAM, with a
33.7% shorter typical setup-limited period. Independent siPath KLayout DRC
and Netgen LVS passed on both sizes. Antenna and electrical violations remain.
[Dual-port PPA, verification and netlists](./1rw1r.md)

The receiver-diode layouts in DFFRAM #207 cleared all nominal antenna
violations at both sizes. The worst ratios were 0.993325× and 0.963× the
applicable foundry limits. At 1 KiB the repaired DFFRAM used 14.7% less
routed die area and 19.2% less estimated workload power than registered ORRAM,
with a 35.2% shorter typical setup period. Both DFFRAM sizes passed RTL,
routed-gate simulation and nine-corner setup and hold at 16.5 ns.
siPath still reports slew, capacitance and fanout violations. The experimental
view bundles and the smaller layouts that meet the 2× project ceiling are
available with the measurements. [Antenna follow-up](https://github.com/AUCOHL/DFFRAM/pull/207) ·
[Post-layout measurements, verification and views](https://github.com/shalan/DFFRAM/blob/ef8e15abcc44b5109de6b35334cb7865f8322989/benchmarks/orram/receiver-diodes.md)

For **1RW with 32-bit words**, the byte-local placer with compact read drivers
and registered bank select reached **31,636 routed bits/mm² at 128 × 32**
and **31,841 at 256 × 32 (1 KiB)**. The best native ORRAM routed LEFs
measure 31,399 and 31,674 respectively. All four DFFRAM byte-local runs at
these depths, using the release and registered bank-select circuits,
exported GDS and passed detailed-route DRC, Magic DRC, XOR and Netgen LVS.
The separate 32-bit comparison covers 32 bytes through 8 KiB and records
remaining timing, electrical and antenna violations.
[32-bit results and routed footprints](./x32.md)

**64-bit baseline measured on 11 December 2026.** At 128 × 64 bits, the 2025.11.10 DFFRAM
latch configuration reproduces the paper's 14,951 bits/mm² with the custom
placer enabled. Packing the right-side control cells raises the placed density
to 23,823 bits/mm². An inverting read driver in the packed design reaches
**27,165 bits/mm²**, an 81.7% improvement over the release. ORRAM reports
31,552 bits/mm² for this capacity. The 1 KiB candidates still have routing
congestion. The measurements use the full macro footprint, including DFFRAM's halo.
[ORRAM paper, Table 1](https://arxiv.org/html/2607.12244v1#S4)

Release 2026.12.12 includes the registered bank select, the 1RW1R wiring
fix and per-configuration macro packaging from DFFRAM #206. The siPath
plugin is on its main branch and can build a child or import an existing
routed run. The GF180 decoder change is tracked separately.
[DFFRAM release](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.12) ·
[DFFRAM #206](https://github.com/AUCOHL/DFFRAM/pull/206) ·
[siPath plugin and examples](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md) ·
[GF180 decoder PR](https://github.com/AUCOHL/DFFRAM/pull/205)

## What the paper compared

The authors selected the densest ORRAM configuration for each size on
SkyWater 130 nm with 64-bit words and byte writes. Across 512 B to 8 KiB they
report 27,734–28,677 bits/mm² for ORRAM with flip-flops and 31,552–32,508
with latches. Their contemporary DFFRAM column spans 14,691–14,951 bits/mm²
and does not identify the storage cells. The paper attributes the difference
to generic placement. The release from November 2025 calls PlaceRAM twice,
then runs OpenROAD routing and extracted timing, Magic DRC, and Netgen LVS.
LibreLane orchestrates those steps. The paper gives no DFFRAM command line or
commit from which to identify its exact run.
[Paper](https://arxiv.org/html/2607.12244v1) ·
[Released flow](https://github.com/AUCOHL/DFFRAM/blob/ba5268492ab1e6135329d571cf9724766233a230/librelane_plugin_dffram/flows.py)

ORRAM has genuine architectural advantages for this comparison. Its
OpenROAD generator directly constructs regular rows, with a shared read
bus and a choice of one, two or four interleaved words per physical row.
In latch mode, columns share an input latch stage. The authors choose the
densest configuration for each capacity. DFFRAM pays for output registers
inside every 16-word slice and its released placer leaves measurable whitespace.
[ORRAM architecture and evaluation](https://arxiv.org/html/2607.12244v1#S3)

The historical DFFRAM figures (26,027–26,557 bits/mm²) come from a table
whose footnote specifies **32-bit** reads. That table predates the change to
two registered 16-word slices per 32-word bank. The released 128 × 32 latch
macro has a LEF outline of 406.18 × 524.96 µm, or 19,209 bits/mm².
The 256 × 32 LEF measures 809.60 × 533.12 µm, or 18,980 bits/mm².
The KLayout and Magic streams match both LEF outlines and data widths.
[Historical table](https://github.com/AUCOHL/DFFRAM/blob/7f72ed4833fffdcdaeb95fccd442e4660ab28f6a/Readme.md#comparisons) ·
[RAM32 restructure](https://github.com/AUCOHL/DFFRAM/pull/182)

### Prebuilt release views

Release 2026.12.12 contains eight verified configurations. The seven
single-port RAMs cover 32 × 8/16/32, 128 × 32 and 256 × 8/16/32.
The eighth is a 32 × 32 2R1W register file. Independent checks of the
published archive confirmed all eight checksum manifests and all 24 GDS
streams. The archive matched the one from release CI byte for byte.
[Downloads, SHA-256 and SDF instructions](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.12) ·
[26 passing release jobs](https://github.com/AUCOHL/DFFRAM/actions/runs/48968161513)

The GDS columns show the result of reading each stream in KLayout for
release 2025.11.10. Numeric entries count the top cell’s input data pins.
Both alternate streams also match the x32 LEF width and height at all
three depths.

| Master | LEF / gate Verilog | DEF | Primary GDS | KLayout GDS | Magic GDS |
| --- | ---: | ---: | --- | ---: | ---: |
| RAM32 | 32 / 32 | 8 | Invalid GDS record | 32 | 32 |
| RAM128 | 32 / 32 | 32 | 32 | 32 | 32 |
| RAM256 | 32 / 32 | 32 | 16 | 32 | 32 |

The archive paths are `gds/<master>.gds`, `klayout_gds/<master>.klayout.gds`
and `mag_gds/<master>.magic.gds`. The primary RAM256 stream measures
434.24 × 446.08 µm. KLayout reports an invalid record at byte 612684 in
the primary RAM32 stream. The release tarball SHA-256 is
`c29829af32ad665f889845dc0ff0f05377ece857f53d645a2168636b336f6e2a`.
[Release and physical views](https://github.com/AUCOHL/DFFRAM/releases/tag/2025.11.10)

The workflow used for that release combined 8-, 16- and 32-bit builds into one directory.
Different builds use identical filenames for each depth and for the run
metrics. A later green CI run at `6d72999` packaged a RAM256 DEF with eight
data pins beside a 32-bit LEF, gate netlist and Liberty. The individual
32 × 8, 32 × 16 and 32 × 32 artifacts from the `f4cc00e` run each had
consistent widths across DEF, LEF, gate Verilog, Liberty and GDS when
extracted into separate directories. The two published 1RW1R benchmark
netlists come from their individual routed runs. [Merged artifact run](https://github.com/AUCOHL/DFFRAM/actions/runs/48947743585) ·
[Per-configuration artifact run](https://github.com/AUCOHL/DFFRAM/actions/runs/48954804627) · [Release workflow](../../.github/workflows/main.yml)

The updated workflow downloads each successful hardening job into its own
directory, checks the producer's SHA-256 for every file, and checks the
interface against the requested size and port variant in DEF, LEF, both
gate netlists, every Liberty corner and the GDS streams. It also compares
the DEF and GDS dimensions with the LEF. The PR builds the same archive
as a main-branch run. Publication requires successful hardening, RTL
verification and packaging, and verifies the archive digest before attaching
it to the tested commit's release. [Packaged-view checker](../../.github/scripts/check_release_views.py)

## Density and closure

The paper-size sweep uses `sky130A/sky130_fd_sc_hd`, one read/write port,
eight write enables, and 64 data bits. Density is `words × data bits ×
1,000,000 / (die width in µm × die height in µm)`.

**The 49 measurements in the 64-bit sweep are post-placement.** For DFFRAM we measured
the die after its second PlaceRAM pass. For ORRAM we measured the die after
generating its placed netlist, testing mux ratios 1, 2 and 4. The CSV's
`stage` column distinguishes these measurements from die dimensions read
from a routed macro's LEF.
[Measured outlines](./outlines.csv)

We ran latch configurations for both generators. Densities are in bits/mm²,
rounded to the nearest integer. The final column
uses the best of the three measured ORRAM mux ratios. DFFRAM's released
placer reproduces the paper at every supported 64-bit depth in this table.

| Capacity (words × bits) | DFFRAM in paper | DFFRAM release reproduced | DFFRAM packed, standard drivers | ORRAM in paper | ORRAM reproduced |
| --- | ---: | ---: | ---: | ---: | ---: |
| 512 B (64 × 64) | 14,691 | unsupported | — | 31,795 | 31,795 |
| 1 KiB (128 × 64) | 14,951 | 14,951 | 23,823 | 31,552 | 32,161 |
| 2 KiB (256 × 64) | 14,817 | 14,817 | 23,436 | 31,977 | 32,307 |
| 4 KiB (512 × 64) | 14,948 | 14,948 | 23,778 | 32,284 | 32,330 |
| 8 KiB (1024 × 64) | 14,879 | 14,879 | 23,586 | 32,508 | 32,519 |

The 1 KiB DFFRAM latch macro shrinks from 783.84 × 699.04 µm to
785.22 × 437.92 µm, a 37.2% reduction in die area. In the default placer,
a side column longer than the bank can consume a nearly empty row per
additional control cell. The experimental option distributes these controls
across rows already occupied by the bank. Both runs use the same storage,
logic, taps, and halo settings. The fraction of die area occupied by logic
rises from 51.6% to 82.2%. For the same 128 × 64 latch shape, the native
ORRAM `generate_ram` command completed routing at ratio 1 and wrote a
720.36 × 353.60 µm LEF (32,161 bits/mm²).

Even perfect packing of the released 1 KiB DFFRAM latch netlist would reach only
about **28,990 bits/mm²**. Its logic cells alone occupy about 282,577 µm²,
excluding diodes, taps and fill. To beat the paper's latch result, the
*entire* macro must occupy less than 259,635 µm². The released netlist
contains 8,192 bit read drivers, 512 additional tristate drivers, and 512
output flip-flops for the sixteen-word slices. The 8,704 `ebufn_2` cells
account for about 98,014 µm².

The second experiment inverts the incoming write data once per bit per
32-word bank. Its 8,192 smaller `einvn_0` drivers restore the data polarity
on read. The 512 drivers that provide the idle bus value retain their
original polarity. The following measurements distinguish the effect of the
circuit change from placement.

| 128 × 64 latch configuration | Die (µm × µm) | Placed bits/mm² |
| --- | ---: | ---: |
| Released placement and read circuit | 783.84 × 699.04 | 14,951 |
| Smaller read drivers alone | 688.16 × 699.04 | 17,029 |
| Packed controls alone | 785.22 × 437.92 | 23,823 |
| Packed controls and smaller read drivers | 688.62 × 437.92 | **27,165** |

At 1 KiB the **81.7% gain is a post-placement comparison** between two
DFFRAM runs. The 32,161 bits/mm² local ORRAM result also has a routed LEF.
The DFFRAM runs at this size yielded placement and congestion evidence.
A routed-to-routed comparison at 128 × 64 remains open.

With both options enabled the DFF variant reaches 25,134 bits/mm², against
ORRAM's published 28,168 for 1 KiB. The combined latch candidate needs
another 13.9% reduction in die area to reach the paper's latch density.
With the same met1–met4 routing settings, global routing reported total
overflow of 3,683 on the release, 32,150 with packed controls and 23,139
with both options. A detailed-routing trial with packed controls still
reported 42,501 violations after its third repair iteration. We stopped that
trial in the fourth iteration. The combined 1 KiB trial ended at global
routing. A routable read-bus layout and lower control fanout are the next
constraints to address before reducing the footprint further.

### Routed footprints at 32 × 32

At **32 words × 32 bits (128 bytes)** both generators completed routing.
We read each macro's width and height from the exported LEF and verified
32 data inputs, 32 data outputs, five address pins and four byte enables.
All configurations use latch storage, one read/write port and the same
SKY130 HD library. This capacity is below the paper's 512-byte starting point.

| Generator and configuration | Routed LEF width × height (µm) | Bits/mm² |
| --- | ---: | ---: |
| DFFRAM release | 401.58 × 136.00 | 18,749 |
| DFFRAM packed controls | 402.50 × 114.24 | 22,270 |
| DFFRAM packed controls and smaller read drivers | 321.54 × 114.24 | 27,877 |
| DFFRAM byte-local word rows, smaller drivers and registered bank select | 356.50 × 92.48 | **31,059** |
| ORRAM, mux 1 | 363.86 × 92.48 | **30,431** |
| ORRAM, mux 2 | 725.88 × 48.96 | 28,813 |
| ORRAM, mux 4 | 1,433.82 × 27.20 | 26,256 |

The packed compact DFFRAM gained **48.7% in routed density** over the release.
The registered word-row macro gained **65.7%** and exceeded the densest
native ORRAM by **2.06%**. OpenROAD's
`design_is_routed` returned true for all three ORRAM runs. Equivalent
extracted timing, antenna, DRC and LVS checks are still open for ORRAM.

All four DFFRAM runs used LibreLane 2.4.2 at a 16.5 ns target and completed
GDS stream-out. Each had zero detailed-router violations, Magic DRC errors,
XOR differences and Netgen LVS errors. Electrical and antenna closure are
still open.

| DFFRAM configuration | Worst setup / hold slack (ns) | Antenna pins | Max slew / max cap violations |
| --- | ---: | ---: | ---: |
| Release | +1.924 / +1.009 | 2 | 1,368 / 697 |
| Packed controls | +2.066 / +0.797 | 3 | 1,376 / 681 |
| Packed controls and smaller read drivers | +1.909 / +1.053 | 2 | 1,323 / 1,028 |
| Byte-local word rows, smaller drivers and registered bank select | +1.979 / +1.393 | 10 | 1,247 / 1,025 |

All 16 byte-write masks, disabled writes and reads of both banks passed on
RAM32 with latches and with flip-flops, for both read circuits.
[Byte-write test](../../verification/tests/byte_writes.v)

## Functional and integration gaps

| Capability | DFFRAM 2025.11.10 baseline | ORRAM |
| --- | --- | --- |
| Sizes and write masks | RAM depths 8, 32, 128, 256, 512, 1024, 2048. Widths 8–64 bits in steps of 8. Byte writes. A 64 × 64 macro for the paper's 512 B row is missing. | Configurable depth, word width and mask granularity, subject to divisibility and cell-library requirements. |
| Read behavior | Registered slice outputs. The upper bank select is combinational in RAM32 and above. | The publication-era 1RW behavioral model reads combinationally and writes on a rising edge. |
| Ports | 1RW RAM, a cautioned 1RW1R variant, and a separate 32-word 2R1W register file. The released RAM32_1RW1R instantiates single-read RAM16 slices. | Native 1RW, 1RW1R, 1R1W and 2R1W. The later manual also describes experimental multiwrite register files with restrictions. |
| Aspect ratio and platforms | Predetermined bank layout and PDK-specific cell mappings. Upstream lists SKY130A latch silicon and flags GF180 hold issues. | Column mux ratios 1, 2, 4, library-based cell selection and native OpenROAD commands. The project documents SKY130 HD and Nangate45 as tested, and calls the module experimental. |

Changing the bank address after a sampled RAM32 read changed the output to
zero before the next clock edge, with both latches and DFFs in Icarus
Verilog 13.0. The same directed test passed on the proposed register-select
fix at `6ebaec5`. This matters for a density comparison. A synchronous
interface needs the cost of its registers, enables and timing constraints
included on both sides. Table 1 supplies no matched post-route timing, power,
or runtime comparison.
[Directed test](../../verification/tests/read_bank_select.v) ·
[Proposed bank-select fix](https://github.com/AUCOHL/DFFRAM/pull/203) ·
[ORRAM behavioral model](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dd72b97f75f882447b59eed94b7ce5cb4918463e/src/ram/test/make_8x8_sky130_behavioral.vok)

In a separate checkout, we applied PR #203 at `6ebaec5` on top of the two
experimental options. The bank-select and byte-mask tests passed with both
storage types. The 32 × 32 latch macro kept the same 321.54 × 114.24 µm die,
passed detailed-route DRC, Magic DRC, XOR and Netgen LVS, and reported
+2.128 ns setup and +0.407 ns hold slack. One antenna pin and 1,323 slew
and 1,025 capacitance violations remained. The footprint table identifies
the registered word-row result separately.

The single-port registered 32-, 128- and 256-word byte-local latch macros
also passed full byte-mask, disabled-cycle and sampled-read tests on the
structural RTL and final routed gate netlists. DFFRAM #206 also includes
Markus Scheck's 1RW1R wiring fix. Both ports passed on the 128- and
256-word SKY130 RTL and synthesized gate netlists. Larger routed
memories and the GF180 decoder still need qualification.
[Single-port functional results](./x32.md#rtl-and-routed-gate-level-simulation) ·
[Dual-port functional results](./x32.md#two-simultaneous-reads-with-1rw1r)

For a competitive result, give both macros the same read latency, PVT, target
clock, activity, I/O loads, routing layers, taps and power-grid requirements.
Report DRC, LVS, antenna, worst setup/hold slack, energy per read/write and
runtime alongside the footprint. Automating the 64-word configuration would
complete DFFRAM's coverage of the paper's five sizes.
[1RW1R issue](https://github.com/AUCOHL/DFFRAM/issues/198) ·
[Dual-port wiring PR](https://github.com/AUCOHL/DFFRAM/pull/194) ·
[GF180 decoder PR](https://github.com/AUCOHL/DFFRAM/pull/205) ·
[OpenROAD RAM manual](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/README.md)

## siPath hard-macro integration

The optional Python plugin can start the DFFRAM compiler from a requested
shape or import an existing routed run. A registered siPath step verified
1,024 physical storage bits in the 402.50 × 114.24 µm child. A parent
synthesized and locked this RAM32 at (60, 60) µm using the LEF, GDS,
extracted SPICE and all nine timing views. This exploratory parent allowed
the child's failed signoff and stopped at macro placement. Independent
siPath checks on the child found an antenna violation and 1,352 slew, 663
capacitance and 32 fanout violations. Setup and hold passed across the nine
timing corners. A qualifying child can use siPath's existing hard-macro
export and parent-view contract. We stopped siPath's separate KLayout LVS
comparison of this child after 15 minutes without a verdict. The producer's
Netgen LVS completed.

For the 32 × 32 candidate with both options, a second siPath run used
KLayout DRC and Magic/Netgen LVS. Both passed, as did extracted setup, hold
and annotation. siPath's verification verdict was **failed** with one antenna
violation, 1,309 slew violations, 1,026 capacitance violations, and 32 fanout
violations. These results apply to the child with the release bank-select circuit.
[Plugin and commands](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md) ·
[siPath revision](https://github.com/shalan/sipath/tree/95ac1b8b747b42316575a00564494236d0620f4b)

## Reproduce the measurements

Start at the root of the DFFRAM checkout. Use an open_pdks root containing
`sky130A` and set `PDK_ROOT` to that directory. These runs used open_pdks
`8afc8346a57fe1ab7934ba5a6056ea8b43078e71`. The DFFRAM sweep used
LibreLane 3.0.17, OpenROAD `dcf36133`, and Yosys `7326bb7d6`. DFFRAM's
pinned LibreLane 2.4.2, OpenROAD `edf00dff`, and Yosys `e97731b9d`
independently reproduced both 128 × 64 latch outlines. The baseline source
is DFFRAM `ba52684`. The ORRAM sweep used OpenROAD `93e80ffb10` in the
`openroad/orfs:26Q4-639-g0a50d3f18` image with the same open_pdks LEF
and nominal Liberty. These are independently specified configurations. The
paper gives only limited settings for its best-density runs.

```sh
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    --run-tag baseline --latch --skip OpenROAD.STAPrePNR --to DFFRAM.PlaceRAM-1 128x64
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    --run-tag packed --latch --pack-control-columns --skip OpenROAD.STAPrePNR \
    --to DFFRAM.PlaceRAM-1 128x64
python3 benchmarks/orram/dffram_outline.py \
    build/sky130A-sky130_fd_sc_hd-latch/RAM128/runs/baseline \
    build/sky130A-sky130_fd_sc_hd-latch/RAM128/runs/packed
```

Repeat for 256, 512 and 1024 words and use `--dff` for flip-flop storage.
To reproduce the two 1 KiB inverting-driver points, run the same commands
with `--compact-read-drivers` and fresh tags.
For a full hardening run, use a fresh tag and omit both `--skip` and `--to`.
The run directory preserves each configuration and step's metrics. The default
`products/RAM<count>` path is shared by different widths and storage modes.

Run each ORRAM point in a fresh OpenROAD process. The example selects the
same 128 × 64 latch configuration as the routed LEF reported above.

```sh
WORDS=128 USE_LATCH=1 COLUMN_MUX=1 openroad -threads 2 -no_init -exit benchmarks/orram/outline.tcl
```

Use `WORDS` of 64, 128, 256, 512 or 1024, `USE_LATCH` of 0 or 1, and
`COLUMN_MUX` of 1, 2 or 4. Setting `ROUTED_LEF` to an output path invokes
the native routing and LEF export. The ordinary sweep stops at placement.
For the 32 × 32 routed comparison, set `WORDS=32`, `BITS=32`,
`USE_LATCH=1`, and a distinct `ROUTED_LEF` filename for each mux ratio.

Run the bank-select test against either checkout's structural models from
that checkout's root. Set `TB` to the path to this branch's test file and
repeat with `USE_LATCH=0` for the DFF case.

```sh
SCL_DIR=platforms/sky130A/sky130_fd_sc_hd
iverilog -g2005 -DFUNCTIONAL -s read_bank_select -Pread_bank_select.USE_LATCH=1 \
    -I "$SCL_DIR" -o /tmp/read_bank_select.vvp "$TB" "$SCL_DIR/block_definitions.v" models/ram/model.v
vvp /tmp/read_bank_select.vvp
```

Run `make -C verification byte-writes` for all four combinations of storage
type and read circuit in the byte-mask check.
