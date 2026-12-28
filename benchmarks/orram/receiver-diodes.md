# Receiver antenna diodes on SKY130 HD 1RW1R RAMs

See [local read trees](./local-read/README.md) for the signoff-clean SKY130 HD 1RW1R layouts, downloadable views and nine-corner comparisons. The measurements below cover the earlier circuits.

These experiments use banked latch macros with 32-bit words, byte write enables and two independently enabled registered reads. The 128-word macro holds 512 bytes and the 256-word macro holds 1 KiB. The antenna multiple is the gate's measured ratio divided by the applicable SKY130 limit on that layer. A multiple above 1 is a foundry-rule violation. The acceptance ceiling for this comparison is 2.00×, inclusive. Counts use the full precision in the OpenROAD report. [SKY130 antenna rules](https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html)

## Measured results

Area and density use the full routed SKY130 HD macro outline. Timing is the setup-limited clock period at typical silicon, 1.80 V, 25 °C and nominal extracted RC. Power is the total estimated from both ports running the same 512-cycle workload at 16.5 ns. The registered ORRAM reference uses a positive-transparent latch and column mux 1. It passed the directed and workload gate simulations at both sizes. [Measurement conditions](./1rw1r.md#measurement-and-reproduction) · [ORRAM configuration tests](./1rw1r.md#orram-gate-level-verification)

| Words × bits | Routed macro | Violating nets / pins | Pins above 2× | Worst ratio / limit | Die area (µm²) | TT period (ns) | TT power (mW) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | DFFRAM baseline | 31 / 51 | 9 | 4.8198× | 149,611 | 11.224 | 3.858 |
| 128 × 32 | DFFRAM receiver repair | 0 / 0 | 0 | 0.993325× | 151,255 | 11.240 | 3.791 |
| 128 × 32 | ORRAM registered | 2 / 2 | 0 | 1.658475× | 185,265 | 11.875 | 4.264 |
| 256 × 32 | DFFRAM baseline | 87 / 121 | 25 | 7.01595× | 306,244 | 11.790 | 7.012 |
| 256 × 32 | DFFRAM receiver repair | 0 / 0 | 0 | 0.963× | 311,686 | 11.519 | 6.829 |
| 256 × 32 | ORRAM registered | 6 / 6 | 0 | 1.67145× | 365,513 | 17.774 | 8.449 |

At 128 × 32 the repaired DFFRAM uses **18.4% less die area** and **11.1% less workload power** than registered ORRAM, with a **5.4% shorter typical setup period**.
At 256 × 32 the repaired DFFRAM uses **14.7% less die area** and **19.2% less workload power** than registered ORRAM, with a **35.2% shorter typical setup period**.

The repaired DFFRAM also used less estimated workload power than registered ORRAM in **all nine matched process and RC corners** at each size. The reduction ranged from **4.7% to 28.5%** at 128 words and **7.7% to 46.2%** at 256 words. Each power estimate uses the same functional stimulus at 16.5 ns and the corner's cell library and extracted parasitics. OpenSTA attributes shared-bus switching to the selected tristate driver. The estimates use zero-delay gate activity and exclude glitch power from timing-dependent transitions. Set `POWER_ALL_CORNERS=1` when running `measure_dual.sh` to reproduce the sweep. [All 54 measurements with internal, switching and leakage power](./receiver-power.csv)

| Words × bits | Worst DFFRAM setup / hold slack at 16.5 ns | Worst ORRAM setup / hold slack at 16.5 ns | Worst setup period, DFFRAM / ORRAM | Corners with a shorter DFFRAM setup period |
| --- | ---: | ---: | ---: | ---: |
| 128 × 32 | +0.630 / +1.497 ns | -3.134 / -0.612 ns | 15.170 / 19.635 ns | 6 of 9 |
| 256 × 32 | +0.310 / +1.760 ns | -14.252 / -1.498 ns | 15.883 / 30.758 ns | 9 of 9 |

At 128 words registered ORRAM has the shorter setup period in the three fast-silicon corners. Its hold slack ranges from −0.612 to −0.068 ns there. Both DFFRAM macros meet setup and hold at 16.5 ns in all nine corners.

Both DFFRAM sizes passed latch and flip-flop RTL, mapped-gate and exact routed-gate simulation. The directed test exercised every address on both ports. The 512-cycle workload checked 896 reads and issued 128 masked writes per size. Both reopened layouts were fully routed with zero routing DRC violations. Magic GDS DRC, KLayout stream-out XOR and Netgen LVS each returned zero errors or differences. [Dimensions, PPA, verification and view hashes](./receiver-diodes.csv) · [All extracted corners](./receiver-diodes-corners.csv) · [Every flagged antenna rule](./receiver-diodes-rules.csv)

### Smaller layouts within the 2× ceiling

The original die outlines also accommodate repairs that meet the 2× project ceiling. The 128-word layout pairs mux diodes with receivers and uses six wire jumps. The 256-word layout keeps the baseline cell placement and retains the wire changes that reduce violations on each net.

| Words × bits | Die area (µm²) | Worst ratio / limit | Nominal violating nets / pins | TT period (ns) | TT power (mW) | Worst setup / hold slack at 16.5 ns (ns) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | 149,611 | 1.907425× | 22 / 36 | 11.131 | 3.883 | +0.800 / +1.608 |
| 256 × 32 | 306,244 | 1.802700× | 22 / 50 | 11.782 | 7.012 | +0.072 / +1.884 |

Both have zero pins above 2×. Both passed routed-gate simulation, nine-corner setup and hold, detailed-routing DRC, Magic DRC, KLayout stream-out XOR and LVS. At 1 KiB, accepting the nominal antenna flags saves 5,443 µm² relative to the clean layout and costs 0.264 ns of typical period and 0.183 mW. The directory includes each routed DEF, its original antenna report and hashes for both routed netlists. Use the corresponding word count's SDC from the parent directory for replay. [2× layouts and measurements](./receiver-layouts/2x/)

The smaller layouts also used less estimated power than registered ORRAM at every measured corner. Their savings ranged from 2.1% to 26.9% at 128 words and from 5.0% to 44.6% at 256 words. [Power by corner](./receiver-power.csv)

### Downloading the verified macro views

The two archives below contain the layouts with **zero nominal antenna violations**. Each includes the final GDS, abstract LEF, routed DEF, gate and powered gate Verilog, SDC, extracted SPICE, three SPEFs, nine Liberty files and nine SDF files. Each archive includes a manifest and SHA-256 checksums. The GDS, LEF, DEF, both netlists and every Liberty model agree on the interface and the layout views agree on the die outline. The siPath electrical findings below apply to both archives. [128 × 32 views, 512 B](./receiver-layouts/RAM128_1RW1R-views.tar.xz) · [256 × 32 views, 1 KiB](./receiver-layouts/RAM256_1RW1R-views.tar.xz)

For example, install and check the 1 KiB macro from the repository root. The small `macro.yaml` beside each archive binds its matching files to siPath corner names and records the child's electrical signoff result. [512 B siPath manifest](./receiver-layouts/RAM128_1RW1R/macro.yaml) · [1 KiB siPath manifest](./receiver-layouts/RAM256_1RW1R/macro.yaml)

```sh
src=benchmarks/orram/receiver-layouts
mkdir -p views/RAM256_1RW1R
cp "$src/RAM256_1RW1R/macro.yaml" views/RAM256_1RW1R/
tar -xf "$src/RAM256_1RW1R-views.tar.xz" -C views
(cd views/RAM256_1RW1R && sha256sum -c SHA256SUMS)
```

For a parent using nominal RC and typical silicon, load `lef/RAM256_1RW1R.lef` and `lib/nom_tt_025C_1v80/RAM256_1RW1R__nom_tt_025C_1v80.lib` from that directory. Each of the 18 Liberty models was linked in a parent with the matching LEF. Address setup paths and clock-to-output paths were checked for both ports.

For gate-level delay annotation use the corresponding `nl/` and `sdf/<corner>/` files with the SKY130 HD cell library. At every corner OpenSTA annotated all **47,036 / 94,355 interconnect delays** and all **15,036 / 30,078 timing checks** at 128 / 256 words. Cell-delay coverage was 20,169 of 37,065 and 40,613 of 74,405. Every residual cell-delay arc in the nominal readback was the tristate enable-to-output path `TE_B → Z`. The routed functional regressions used the gate netlists with functional cell models. [SDF readback test](../../verification/check_sdf.tcl) · [Timing-view regeneration](./timing_views.sh)

The converter below lets existing DFFRAM users read the dot-delimited OpenSTA SDFs from the #206 package. DFFRAM's flattened instance names contain literal dots. The converter changes hierarchy separators and preserves escaped instance names and delay values. All 72 converted SDFs from the eight #206 configurations passed the interconnect and timing-check readback. The native writer in this branch emits the slash-delimited form directly. [Converter](../../scripts/python/opensta_sdf.py) · [Compiler timing step](../../librelane_plugin_dffram/scripts/sta_post_pnr.tcl)

```sh
python3 scripts/python/opensta_sdf.py "$original_sdf" > macro-portable.sdf
```

## ORRAM's placement and routing

At OpenROAD revision `93e80ffb10`, ORRAM constructs the storage, read buses, decoders and buffers in regular rows and columns. Its generator inserts its configured fillers, calls global routing and runs TritonRoute with pin access and via generation. The generator has no explicit diode-insertion, antenna-jumper or antenna-repair call. All four SKY130 HD reference DEFs in this experiment contain zero `sky130_fd_sc_hd__diode_*` instances. [Generator command sequence](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.tcl#L575-L577) · [Router implementation](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.cpp#L2367-L2385) · [ORRAM paper, section 3](https://arxiv.org/html/2607.12244v1#S3)

| ORRAM reference | 128 × 32 violating nets / pins | Worst multiple | 256 × 32 violating nets / pins | Worst multiple |
| --- | ---: | ---: | ---: | ---: |
| Native asynchronous reads, column mux 1 | 3 / 3 | 1.458× | 10 / 14 | 1.399× |
| Registered with enables, column mux 1 | 2 / 2 | 1.658× | 6 / 6 | 1.671× |

The registered 1 KiB reference's worst check is on the write select for word 106, at the `gcand/A` input. Its met1 partial side-area ratio is 668.58 against a limit of 400. The column-mux-1 references use shared tristate buses and contain no mux2 or mux4 cells. The paired-diode DFFRAM 1 KiB layout has 192 mux2 and mux4 cells, with 55 of 104 failing receiver pins on these cells. That identifies a source of DFFRAM violations specific to its bank-read topology. The remaining difference also includes floorplan and routed geometry. [Registered ORRAM build](./registered_orram.tcl) · [Interface and gate verification](./1rw1r.md#orram-gate-level-verification)

## Using a prior route to place diodes

The optional `--receiver-diode-map` argument accepts a CSV with `net,pin` columns. Each row names a connected bank-control input such as `EN1,DEC1.AND0/B`. The generator checks the flattened connectivity, reserves an unused existing diode on that net when available, and creates a SKY130 HD `diode_2` otherwise. The custom placer places the diode beside the receiver before filling the row. Multiple diodes can straddle a receiver and well taps retain their spacing. The placed and routed Verilog views include the inserted cells. Omitting the option uses the ordinary banked layout.

For a 1 KiB macro, start with the routed ODB and antenna report from the same unmodified `--banked-dual-read` design. Use the OpenROAD build that wrote the ODB to extract the receiver map. Set `PDK_ROOT` to the directory containing `sky130A`.

```sh
INPUT_ODB="$PWD/baseline/ram.odb" \
ANTENNA_REPORT="$PWD/baseline/antenna.rpt" \
EXPAND_BANK_CONTROLS=1 OUTPUT_MAP="$PWD/receivers.csv" \
    openroad -no_init -exit benchmarks/orram/receiver_inputs.tcl

./dffram.py 256x32 --manual-pdk --pdk-root "$PDK_ROOT" \
    -p sky130A -s sky130_fd_sc_hd -v 1RW1R --latch --banked-dual-read \
    --receiver-diode-map "$PWD/receivers.csv" --run-tag receiver-diodes \
    --to OpenROAD.GeneratePDN -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0
```

With the report and `EXPAND_BANK_CONTROLS=1`, the map includes the reported pins plus the repeated mux data, read-clock and enable inputs used in the experiment. Omitting `EXPAND_BANK_CONTROLS` selects only reported receivers. Adding `ANTENNA_MULTIPLE=2` selects reported receivers strictly above 2×. Omitting the report and expansion emits every bank-control input. To reproduce a 512-byte macro, substitute `128x32` and its own baseline database and report. After placement, use the common met4 route and run the independent check to collect the new antenna report. [Common route and verification commands](./1rw1r.md#measurement-and-reproduction) · [Receiver-map generator](./receiver_inputs.tcl)

### Checking and repairing the remaining wires

The routed geometry determines which gates benefit from a diode. A metal segment can reach a receiver long before a higher layer connects it to the protection diode. For these receivers the benchmark inserts two vias and a short section of upper metal into one long segment. The proposer considers the offending layer, receiver location, wires, vias and power grid. The signal-layer ceiling is met4. Every proposed layout is reopened and checked independently. [Jumper implementation](./antenna_jumpers.py)

The following commands take a routed directory with `ram.def`, `ram.sdc`, `antenna.rpt` and `independent.log`. Run them in the common OpenROAD environment with absolute paths. The threshold checker returns a failure when any measured ratio exceeds the requested multiple. It cross-checks the raw pin and net counts against the independent OpenROAD log.

```sh
bench="$PWD/benchmarks/orram"
route="$PWD/compare-$WORDS/dffram"
candidate="$PWD/repaired-$WORDS"
python3 "$bench/antenna_jumpers.py" "$route" "$candidate" --multiple 2 --span 1
(
    cd "$candidate"
    SDC="$route/ram.sdc" openroad -no_init -exit "$bench/reopen_receiver_def.tcl"
    ROUTED_ODB="$candidate/ram.odb" openroad -no_init -exit "$bench/check_dual_route.tcl" > independent.log
)
python3 "$bench/antenna_report.py" "$candidate" --max-multiple 2
sh "$bench/measure_dual.sh" dffram "$WORDS" "$candidate" "$candidate/measured"
# Run in the LibreLane environment. Use the post-PDN directory for the same placement.
sh "$bench/signoff_dual.sh" "$WORDS" "$candidate" "$pdn" "$candidate/gds-checks"
```

The 128-word selective map reserved 371 diodes, including 108 new cells. After detailed routing, one receiver exceeded 2×. The first pass above repaired it. A second pass from the reopened candidate using `--multiple 1 --span 1` addressed the six remaining foundry-limit violations. The full verbose scan found the worst of 173,760 applicable checks at 397.33/400 on a met1 `FLOATBUF0` input, or **0.993325×**. [Threshold checker](./antenna_report.py) · [Reopen the routed DEF](./reopen_receiver_def.tcl)

The 256-word selective map reserved 876 diodes, including 222 new cells. Its initial met4 route had 23 nominal flags on 23 pins. Seven nets exceeded 2×. To reproduce the archived layout, run two successive passes with `--multiple 1 --span 1`, reopening the output of each pass. The first inserted 23 jumps and left four flagged pins. The second inserted four jumps and left one. Run the last pass with `--multiple 1 --span 1 --nearest-segment`. It makes one 0.68 µm met3 jump on the met2 wire that feeds the address-buffer input in bank 1, block 1. That gate had measured 504.03 against 400. Across 353,423 applicable checks on the final layout, the largest ratio was 385.20/400 on the met2 `A1BUF[0]` input in bank 1, block 0, or **0.963×**.

Protecting every bank-control input was less effective. At 128 words it added 2,730 cells, expanded the die to 182,127 µm², and still left nine violating pins with a peak of 3.309× before jumper repair. The selective map used 151,255 µm² and had seven violating pins at that stage. At 256 words the all-input map added 5,545 diodes and occupied 371,919 µm², exceeding the registered ORRAM outline of 365,513 µm². It still had five failing pins and a 3.321× peak.

An upper-metal jump can separate a different receiver on the same net from its diode. For several trial routes of the same placed macro, the command below retains changes that improved the measured worst multiple on each net. Ties favor fewer failing pins. It checks that all inputs passed independent routing DRC and match in placement, supplies and signal connectivity. Reopen the combined DEF, repeat the antenna check and verify the result through GDS and LVS. [Per-net repair selection](./retain_antenna_repairs.py)

```sh
python3 "$bench/retain_antenna_repairs.py" "$route" "$PWD/selected" "$trial1" "$trial2"
```

### Rechecking the archived layouts

The compressed DEFs include the actual diodes, wires, vias and supply geometry. Each has a matching producer SDC. Starting in the repository root, use the common OpenROAD image to recreate the gate Verilog, abstract LEF and ODB, verify the antenna counts, and simulate and time the macro. The public CSV records the SHA-256 of each uncompressed DEF and its regenerated gate netlist.

```sh
words=128
top=RAM${words}_1RW1R
bench="$PWD/benchmarks/orram"
route="$PWD/recheck-$words"
mkdir -p "$route"
gzip -dc "$bench/receiver-layouts/$top.def.gz" > "$route/ram.def"
(
    cd "$route"
    SDC="$bench/receiver-layouts/$top.sdc" openroad -no_init -exit "$bench/reopen_receiver_def.tcl"
    ROUTED_ODB="$route/ram.odb" openroad -no_init -exit "$bench/check_dual_route.tcl" > independent.log
    python3 "$bench/antenna_report.py" . --max-multiple 2
)
sh "$bench/measure_dual.sh" dffram "$words" "$route" "$route/measured"
# In the LibreLane image
sh "$bench/signoff_dual.sh" "$words" "$route" - "$route/gds-checks"
```

Set `words=256` for 1 KiB. To obtain the actual peak even on a design with zero violations, reopen its ODB in OpenROAD and run `check_antennas -verbose -report_file all-antenna.rpt`. Give that file to the threshold checker with `--verbose-report all-antenna.rpt`. [Archived DEFs and constraints](./receiver-layouts/) · [Full GDS and LVS check](./signoff_dual.sh)

### Importing the repaired macro in siPath

For a pregenerated macro, instantiate `RAM256_1RW1R` as `u_ram` in the parent Verilog. After unpacking the views above, add this entry to the parent YAML next to the `views/` directory.

```yaml
macros:
  - inst: u_ram
    views: views/RAM256_1RW1R
    allow_failed_signoff: true
```

The explicit flag enables exploration with the electrical violations recorded below. Without it the merged siPath refuses these views. In separate test parents siPath loaded all nine corner paths, synthesized the parent RTL, floorplanned the design and placed each macro. Reopening each parent's OpenDB confirmed a locked `u_ram` block of the correct master at (60, 60) µm. The parent tests ended at macro placement. [Parent RTL example](https://github.com/shalan/sipath/blob/84b8b7de0d55546409a7693d916febd3ea66f422/plugins/dffram/README.md#use-a-child-in-a-parent)

Set `producer` to the matching receiver-map LibreLane run directory containing `resolved.json` and `final/`. Set `route` to the reopened archive directory above. The importer checks the abstract dimensions, detailed routing DRC report and met4 signal-layer ceiling. The merged plugin loaded both archived layouts and counted 4,096 and 8,192 physical storage bits, respectively. It measured 27,080 and 26,283 stored bits/mm² from their die outlines. [siPath DFFRAM plugin](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md)

```sh
sipath-dffram import "$producer" --routed-dir "$route" > "$route/child.yaml"
sipath run "$route/child.yaml" "$route/child-run"
```

The separate siPath signoff used the producer SDC and the same Netgen LVS check as the original benchmark. Both repaired layouts passed its KLayout DRC, density, antenna and LVS checks. Electrical design-rule checks still failed. At 128 words, one shared read bus feeding an output register and its diode measured 5.45 ns slew against a 0.75 ns limit. Several tristate driver pins on that bus report the same transition. [siPath check counts and benchmark conditions](./receiver-diodes.csv) · [Original siPath check configuration](./1rw1r.md#routed-layout-checks)

| Words × bits | KLayout DRC | Netgen LVS | Antenna | Slew flags | Capacitance flags | Fanout flags |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 128 × 32 | 0 | Match | 0 | 9,541 | 8,426 | 393 |
| 256 × 32 | 0 | Match | 0 | 19,609 | 16,903 | 787 |

Under the common comparison SDC at nominal RC and typical silicon, OpenSTA reported 8,848 slew and 8,208 capacitance flags for the clean 128-word DFFRAM, and 13,151 and 8,228 for registered ORRAM. At 256 words the counts were 17,702 and 16,421 for DFFRAM, and 29,570 and 16,441 for ORRAM. The two flows use different constraints. The common comparison SDC has no explicit maximum fanout. [Corner-by-corner electrical counts](./receiver-power.csv) · [Common SDC](./dual_port.sdc)

### Moving existing diodes at fixed area

A second experiment starts from the [paired-diode trial](./1rw1r.md#placing-antenna-diodes-beside-their-receivers). It permutes only existing mux-data diode positions and row orientations. Its assignment uses cell-origin Manhattan distance weighted by the reported violation multiple. The flattened Verilog supplies the original diode and receiver connectivity. The comparison script requires NumPy and SciPy.

```sh
words=256
top=RAM${words}_1RW1R
python3 benchmarks/orram/reassign_mux_diodes.py "$words" \
    "$pdn/$top.def" "$pdn/$top.nl.v" benchmarks/orram/1rw1r-antenna.csv \
    "$PWD/diode-sites"
```

Use `diode-sites/$top.def` as `PLACED_DEF` and the original producer SDC for the reroute. The script also writes the assigned sites and before/after distances to `assignments.csv`. The measured mean distance to earlier failing mux-data receivers fell from 209.10 to 15.14 µm for 14 inputs at 128 words and from 240.53 to 12.78 µm for 49 inputs at 256 words. [Site assignment](./reassign_mux_diodes.py)
