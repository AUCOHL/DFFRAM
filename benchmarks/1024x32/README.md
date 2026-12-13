# 1024 × 32 RAM (4 KiB)

Each memory holds 32,768 bits, takes a 10-bit word address and has four byte-write enables. Native SKY130 DFFRAM passed RTL simulation on main as both `RAM1024` (1RW) and `RAM1024_1RW1R` (one read/write port and one independent read port). The monolithic 1RW byte-local build reached GDS, LEF, Liberty and SDF. Antenna and electrical limits remain open. Release 2026.12.13 goes up to 256 × 32 on SKY130. [1RW CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421193) · [1RW1R CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421172) · [Release](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.13)

## Monolithic 1RW post-layout results

| SKY130 HD 1024 × 32 | Byte-local baseline | Enable port beside its buffer |
| --- | ---: | ---: |
| Routed die, µm | 368.46 × 2790.72 | 368.46 × 2790.72 |
| Area, mm² / density, bits/mm² | 1.028269 / 31,867 | 1.028269 / 31,867 |
| Independently checked routing DRC markers | 0 | 0 |
| Signal connectivity | Fully routed | Fully routed |
| Extracted TT setup-limited period, ns | 22.37854 | 18.23151 |
| Setup / hold slack at 16.5 ns, ns | −2.937363 / +1.525081 | −0.951883 / +1.531708 |
| TT workload power at 16.5 ns, mW | 64.03738 | 64.03047 |
| Nominal antenna violations, nets / pins | 379 / 514 | 378 / 513 |
| Nets / pins above 2× | 143 / 150 | 143 / 150 |
| Largest antenna ratio / limit | 27.715725× | 27.715725× |

The baseline has 3,403,816 µm of signal wire and 534,363 vias. The producer used OpenROAD `edf00dff99`. OpenROAD `93e80ffb10` reopened the DEF, confirmed connectivity and measured the same zero routing DRC count. Both stream-outs passed their geometric XOR. On the worst antenna net, bank 3's read mux drives input A3 of the 512-word mux on bit 4. OpenROAD measured 11,086.29 against a met4 limit of 400. [Cell area breakdown](./routed-cell-areas.csv)

RTL and the producer's exact routed netlist each passed all 16 byte-write masks at every address and the ten address-bit checks. The independent export passed a second simulation with 384 checked reads and 128 masked writes in 512 cycles. The routed producer netlist SHA-256 is `31783fa2e57dad1f40cbae204538450517edac1ff3baff9d1a469fc4a41b538a`. Both columns have the same independent gate-netlist SHA-256, `98d48a3bda480328a507274dd90ead075477590d5667738f5a76e49465d077e2`. [Directed tests](../../verification/tests) · [Workload](./single_port_activity.v)

The producer wrote three extracted SPEFs, nine Liberty models and nine SDFs. Standalone OpenSTA read all nine SDFs against the producer's routed gates. In each corner, 255,848 of 255,848 interconnect arcs and 116,895 of 116,895 timing checks were annotated. The SDFs cover 140,703 of 210,335 cell delay arcs. [SDF check](../../verification/check_sdf.tcl)

DFFRAM's release validator matched 80 signal pins, the outline and the top name across LEF, DEF, routed gate netlists, nine Liberty models and three GDS files. The full SKY130 KLayout deck with FEOL, BEOL and off-grid checks enabled and SRAM exclusions disabled found **zero markers** in the byte-local DFFRAM GDS and **1300 markers** in the fresh OpenRAM GDS. The DFFRAM baseline's setup-limited period ranged from **15.898 ns** at fast/minimum RC to **39.005 ns** at slow/maximum RC. Hold slack was positive at all nine matched corners. One corner met setup at 16.5 ns. [Corner-by-corner results](./routed-corners.csv) · [Verification counts and view hashes](./routed-verification.json)

Both columns use nominal extracted RC, 1.80 V, 25 °C, 3.3 ns input and output delays, 0.25 ns clock uncertainty and 0.0334 pF output load. Power uses per-driver activity for 34,816 tristate drivers. The baseline had 31,839 slew and 28,059 capacitance violations at TT. Its limiting path starts at `EN0` and ends at a byte write clock gate. Moving the east-side port from y = 88.74 to 2435.42 µm shortened its wire from 2765.28 to 25.58 µm. The revised route has 31,836 slew and 28,059 capacitance violations. [Exact two-hunk enable-port change](./enable-route.patch) · [Measurement script](./measure_single.sh) · [Timing and workload constraints](./single_port.sdc)

On the byte-local detailed route, the first pass of met5 jumpers reduced the nets above 2× from 143 to 39 and raised the worst ratio from 27.716× to 40.579×. Selecting independently measured repairs per net across several trials reduced both numbers to **22 nets and 26.018×**. The combined route passed an independent connectivity and routing DRC check. [Detailed-route results and DEF hashes](./routed-antenna.csv) · [Jumper generation](../orram/antenna_jumpers.py) · [Repair selection](../orram/retain_antenna_repairs.py)

## Building 4 KiB from hard macros

All four wrappers below were simulated. The area column sums the LEF rectangles of the child macros. The parent also needs a bank decoder, read muxes, clock and power distribution, spacing and routing. Parent area, extracted timing, power, antenna, DRC and LVS are unmeasured.

| Technology and ports | Child arrangement | Child area sum (mm²) | Verification at 1024 × 32 |
| --- | --- | ---: | --- |
| [SKY130 DFFRAM 1RW](./DFFRAM1024x32_1RW_banked.v) | 4 × released `RAM256` | 1.749017 | Routed child gate netlists with parent RTL. All 16 byte masks at each of 1024 addresses (16,384 masked writes and readbacks), disabled writes and all ten bank-select address-bit checks passed. |
| [SKY130 DFFRAM 1RW1R](./DFFRAM1024x32_1RW1R_banked.v) | 4 × experimental `RAM256_1RW1R` | 1.246746 | Routed child gate netlists with parent RTL. Both ports passed at all addresses and held their sampled outputs across address changes. A separate 512-cycle workload passed 896 read checks and issued 128 masked writes. |
| [SKY130 OpenRAM 1RW1R](./openram_1024x32_banked.v) | 2 × `sky130_sram_2kbyte_1rw1r_32x512_8` | 0.569077 | Published behavioral models with parent RTL passed the same 512-cycle workload. Read data launches after the falling edge. |
| [GF180MCU-D foundry SRAM 1RW](../gf180/foundry_x32.v) | 2 depth banks × 4 `sram512x8m8wm1` byte lanes | 1.675202 | Foundry Verilog models passed masked writes and readbacks across all 1024 addresses. Yosys preserved eight macros with the 5 V TT Liberty. |

For the SKY130 DFFRAM integrations the upper two address bits choose the bank. Each read port registers its bank number on the child's sampling edge. Both wrappers preserve four macro instances when elaborated with the corresponding functional or powered child netlists. The 256 × 32 1RW1R child has outstanding siPath slew, capacitance and fanout violations. [Dual-port hard macro and manifest](../orram/receiver-layouts) · [Electrical checks](../orram/receiver-diodes.md#importing-the-repaired-macro-in-sipath)

The OpenRAM 512 × 32 GDS placement boundary and LEF both measure 683.10 × 416.54 µm. OpenRAM also provides native 1024 × 32 generator configurations. Its historical single-macro 4 KiB result was 75,014 bits/mm², compared with 26,196 for the contemporary DFFRAM compiler. Those older layouts predate the placement measurements below. [512 × 32 OpenRAM macro](https://github.com/VLSIDA/sky130_sram_macros/tree/965df150c754fe2b3f93a0bd1f9883eb114279b2/sky130_sram_2kbyte_1rw1r_32x512_8) · [OpenRAM 1RW config](https://github.com/VLSIDA/OpenRAM/blob/2f7b3866418ac1ce17ad959207a1489033d8c577/macros/sram_configs/sky130_sram_4kbyte_1rw_32x1024_8.py) · [1RW1R config](https://github.com/VLSIDA/OpenRAM/blob/2f7b3866418ac1ce17ad959207a1489033d8c577/macros/sram_configs/sky130_sram_4kbyte_1rw1r_32x1024_8.py) · [Historical layout table](https://github.com/AUCOHL/DFFRAM/blob/7f72ed4833fffdcdaeb95fccd442e4660ab28f6a/Readme.md#comparisons)

## Native SKY130 placement and gate tests

On DFFRAM main `03fa75b`, OpenROAD verified 32,768 legally placed latch bits in both one- and two-word-row arrangements. The native RTL and byte-local placed gate netlist each passed 16,384 masked writes and readbacks, plus the registered-read check on every address bit. The gates also passed the 512-cycle single-port workload with 384 read checks and 128 masked writes. In the latch design the byte enables and address select the write gate before the falling edge. Changing the write controls only after that edge failed the gate-level workload. The reported stimulus sets them in the preceding high phase. [Placement check](../../verification/check_word_rows.tcl) · [Single-port workload](./single_port_activity.v)

| Native 1RW placement | Width × height (µm) | Bits/mm² |
| --- | --- | ---: |
| DFFRAM byte-local, standard halo | 368.46 × 2790.72 | 31,867.16 |
| DFFRAM paired rows, standard halo | 729.56 × 1398.08 | 32,126.02 |
| DFFRAM paired rows, 0.46 µm side halo | 724.96 × 1398.08 | 32,329.86 |
| ORRAM positive-transparent latch, mux 4 | 1445.78 × 701.76 | 32,296.77 |

The one-site side halo preserves the 2.72 µm vertical halo on each edge. The resulting 0.10% placement density advantage is small enough that the final routing and physical checks matter.

The older single-port byte-local DFFRAM sweep used the release bank-select circuit and measured 368.00 × 2790.72 µm (31,906.99 bits/mm²). [Earlier placement sweep](../orram/outlines.csv) · [ORRAM results and placed-netlist hashes](./orram.csv)

Using OpenROAD `93e80ffb10` and SKY130 HD, the automatic ORRAM latch (`dlxtn_1`, mux 4) returned the current data input `deadbeef` from word 0 with writes disabled. The expected value was `12345678`. With the positive-transparent latch (`dlxtp_1`), single-port mux ratios **1, 2 and 4** all passed full-word and masked readbacks at every address. Mux 4 preserved the same footprint. [Single-port retention test](./orram_single_retention.v)

On native **1RW1R**, positive-latch mux 1 passed the 512-cycle dual-port workload at **22,489.51 placed bits/mm²**. Positive-latch mux 4 reached 24,059.91 placed bits/mm² and failed on cycle 0. The independent port returned unknown bits from address 113 during a masked write to address 200. The workload samples native ORRAM's combinational output. DFFRAM's two outputs are registered. [Workload](../orram/dual_port_activity.v) · [Gate results](./orram.csv)

## Antenna placement at 4 KiB

These five global-routing estimates use the same 368.46 × 2790.72 µm byte-local die, power grid, OpenROAD `93e80ffb10`, two threads and met1 through met5. All five finished global routing with zero overflow. The reported multiple is measured antenna ratio divided by the applicable foundry limit. Detailed-route antenna checks determine acceptance against the 2× project ceiling. [Full counts, worst nets, estimated wirelength and report hashes](./global-antenna.csv)

| Placement | Nets / pins above foundry limit | Nets / pins above 2× | Worst multiple |
| --- | ---: | ---: | ---: |
| Original | 262 / 425 | 103 / 120 | 28.403× |
| Existing mux diodes moved to receiver-near sites | 205 / 356 | 63 / 80 | 43.421× |
| Same diode sites, 16 control ports moved near their receivers | 190 / 338 | 59 / 75 | 18.325× |
| Diodes placed against 108 selected gate inputs | 194 / 338 | 53 / 63 | 26.348× |
| Same 108 protected inputs, 16 control ports moved | 191 / 329 | 66 / 77 | 24.093× |

The site reassignment shortened the mean distance to 139 previously flagged mux inputs above 2× from 637.41 to 17.49 µm. Its worst flag was on the external `EN0` wire. Moving the east-side `EN0` pin from y = 88.74 to 2424.54 µm, close to its buffer, cleared that flag. The largest remaining ratio was on a met2 mux input. Moving all control pins in the 108-receiver design increased the number of nets above 2×.

The receiver-directed placer reused 82 diodes and added 26. All 108 diodes abutted their named receiver, had the correct signal and four supply connections, and fit within the original die. OpenROAD checked the placement of every storage bit. The selection started with the 120 pins above 2× in the original global report. Twelve were diode terminals and remain included in the violation counts. The input map contains the other 108 pins. [Receiver selection](../orram/receiver_inputs.tcl) · [Placer](../../librelane_plugin_dffram/scripts/odbpy/placeram/word_rows.py)

The two byte-local post-PDN gate netlists passed the ten address-bit checks and all 16,384 masked writes and readbacks. The original netlist SHA-256 was `d9a47c1a54a6061559c736b636e9ef267b6b5bcd69376ff0b2994f14ea6c0650`. The receiver-directed netlist SHA-256 was `773ad9046439507e700b240de68aebf111e7c50460f460f68b1becf76133cb04`. At 32 × 32, byte, paired and column placement also passed the diode abutment and supply checks and all 512 masked writes and readbacks.

Using the **detailed-route** violations as the starting point, the placer protected 3,954 inputs across their bank receiver families. It reused 3,395 diodes and added 559. Every diode had the correct signal and supply connections. The largest same-row gap in a receiver cluster was 0.92 µm. The new outline measures 371.22 × 2790.72 µm. The placed gates passed the same 16,384 masked writes and readbacks. With the original controls this layout had **13 nets / 16 pins above 2×** at global routing and a 42.903× peak. Moving the 16 control pins near their receivers reduced those counts to **6 nets / 8 pins** and the peak to **11.521×**. These two rows measure global routing. [Reported wirelength, antenna counts, dimensions and report hashes](./global-antenna.csv)

To reproduce the five estimates, set `PDK_ROOT` to the SKY130 root and `POST_PDN` to the byte-local post-PDN directory. Export `PLACED_DEF="$POST_PDN/RAM1024.def"` and `SDC="$POST_PDN/RAM1024.sdc"`. Run each trial in a separate directory. The first command produces the original `antenna.rpt`. The second assigns the existing diode sites, using weights from the producer's original OpenROAD `edf00dff99` global route. Use that output DEF as `PLACED_DEF` for the moved-diode trial. Apply the port-placement script to it for the third row. [Global routing](./probe_antenna.tcl) · [Mux weights](./mux-receiver-weights.csv) · [Control port placement](./receiver_edge_pins.tcl)

```sh
bench=/absolute/path/to/DFFRAM/benchmarks
openroad -threads 2 -no_init -exit "$bench/1024x32/probe_antenna.tcl"
python3 "$bench/orram/reassign_mux_diodes.py" 1024 "$PLACED_DEF" "$POST_PDN/RAM1024.nl.v" \
  "$bench/1024x32/mux-receiver-weights.csv" moved
```

For the fourth row, run the following with the OpenROAD version that wrote the post-PDN ODB. Build the same byte-local macro with `--receiver-diode-map "$PWD/receivers.csv"`, then repeat the global route. The fifth row also applies the control port placement to this new DEF.

```sh
INPUT_ODB="$POST_PDN/RAM1024.odb" ANTENNA_REPORT="$PWD/antenna.rpt" \
  ANTENNA_MULTIPLE=2 OUTPUT_MAP="$PWD/receivers.csv" \
  openroad -no_init -exit "$bench/orram/receiver_inputs.tcl"
```

## Native OpenRAM 1RW layout

The SKY130 OpenRAM compiler generated a 1024 × 32 1RW layout with byte writes and automatic words per row. Its LEF and GDS placement boundary both measure **809.115 × 351.290 µm**, or **0.284234 mm² and 115,285 bits/mm²**. The template includes one spare row and column. The tests tie the spare inputs low and use the 32 ordinary data bits. The behavioral model passed masked writes and readbacks at every address and the seeded 512-cycle workload. [Compiler configuration](../openram/sky130_1rw.py) · [Mask test](../x32_mask_test.v) · [Single-port workload](./single_port_activity.v)

The monolithic DFFRAM contains 32,768 `sky130_fd_sc_hd__dlxtp_1` storage latches. Each measures 5.52 × 2.72 µm in the HD LEF. The latches alone occupy **0.491992 mm²**, or **1.73× the entire generated OpenRAM layout**. The per-bit read drivers add another 0.163997 mm². Matching that OpenRAM footprint would require a different storage implementation. [Physical cell area report script](../orram/cell_areas.tcl)

At TT, 1.80 V and 25 °C, the analytical Liberty model gave an 8.271 ns setup-limited parent period with a falling-edge launch and the common parent constraints. Its clock internal-power tables produced an unusable estimate of 20.7 MW. KLayout reported **1300 markers** with the SKY130 `sky130A_mr.drc` deck and SRAM exclusions disabled (1270 `nsdm.1`, 26 `psdm.1`, 4 `nwell.6`). Extracted circuit characterization and layout signoff remain open. [Timing harness](./openram_sta.tcl) · [Parent constraints](./single_port.sdc)

To regenerate these views, follow the pinned [OpenRAM environment setup](../openram/README.md#reproduce). From the DFFRAM checkout, use its automatic row organization and check the generated GDS using the same rule deck. The measured GDS SHA-256 was `335dee9c12d387e2b1de620c53a8ac2a18fed15015f892ecabc21274c255c11b`.

```sh
export OPENRAM_WORDS=1024
unset OPENRAM_WORDS_PER_ROW
python3 "$OPENRAM_HOME/../sram_compiler.py" benchmarks/openram/sky130_1rw.py
dir=single-1024x32-auto
top=sky130_sram_1rw_32x1024_8
bench="$PWD/benchmarks/1024x32"
verilator --binary --timing --trace --timescale 1ns/1ps -Wno-fatal \
  --top-module single_port_activity -DOPENRAM_1RW "-DRAM_TOP=$top" --Mdir "$dir/obj" \
  benchmarks/1024x32/single_port_activity.v "$dir/$top.v"
(cd "$dir" && obj/Vsingle_port_activity && \
  ACTIVITY_VCD="$PWD/activity.vcd" MACRO_LIB="$PWD/${top}_TT_1p8V_25C.lib" \
  sta -no_splash -exit "$bench/openram_sta.tcl")
klayout -b -r "$PDK_ROOT/sky130A/libs.tech/klayout/drc/sky130A_mr.drc" \
  -rd "input=$dir/$top.gds" -rd "top_cell=$top" -rd "report=$dir/drc.xml" \
  -rd feol=true -rd beol=true -rd offgrid=true -rd sram_exclude=false
```

## Reproduce the checks

To build the monolithic 1RW latch macro, run the following in the DFFRAM environment with SKY130 HD enabled. The 1024-word platform clock target is 16.5 ns. For the paired trial, replace `--word-rows byte` with `--word-rows paired --horizontal-halo 0.46` and stop at `--to OpenROAD.GeneratePDN`. This reserves one 0.46 µm site on either side. Route the resulting `RAM1024.def` and its `RAM1024.sdc` with OpenROAD `93e80ffb10`, setting `PLACED_DEF`, `SDC` and `ROUTE_MAX_LAYER=met5`. [Routing script](../orram/route_from_def.tcl)

```sh
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
  --latch --compact-read-drivers --word-rows byte --run-tag byte4k \
  --skip OpenROAD.STAPrePNR -c RT_MAX_LAYER=met5 -c DRT_THREADS=6 1024x32
make -C verification rtl-x32 WORDS=1024 VARIANT=DEFAULT USE_LATCH=1 MASK_PASSES=16
```

To reproduce the monolithic baseline, set `producer` to the absolute path of its completed `OpenROAD.DetailedRouting` stage. In an empty directory, use OpenROAD `93e80ffb10` for the independent database and parasitic extraction. For the enable-port experiment, apply the supplied patch to the baseline's normalized `ram.def` in a separate directory, reopen it, and repeat the measurements.

```sh
repo=/absolute/path/to/DFFRAM
bench="$repo/benchmarks"
make -C "$repo/verification" gate-level WORDS=1024 VARIANT=DEFAULT MASK_PASSES=16 \
  GATE_NETLIST="$producer/RAM1024.nl.v"
cp "$producer/RAM1024.def" ram.def
SDC="$producer/RAM1024.sdc" openroad -threads 2 -no_init -exit "$bench/orram/reopen_receiver_def.tcl"
ROUTED_ODB="$PWD/ram.odb" openroad -threads 2 -no_init -exit "$bench/orram/check_dual_route.tcl" > independent.log
openroad -no_init -exit /dev/stdin <<'TCL'
read_db ram.odb
write_def ram.def
TCL
sh "$bench/1024x32/measure_single.sh" dffram "$PWD" measured
mkdir enable
patch -l -s -o enable/ram.def ram.def < "$bench/1024x32/enable-route.patch"
```

From the repository root, export `PDK_ROOT` as the absolute path to a directory containing `sky130A`. The tests use Icarus Verilog and the SKY130 HD functional cell models. Unpack the DFFRAM children and verify the checksums before simulation.

| Simulated routed child | Gate netlist SHA-256 |
| --- | --- |
| `RAM256.nl.v` | `24be4664ed282086dee25817653e28831a1592878c17abf8d38c2f245301e895` |
| `RAM256_1RW1R.nl.v` | `444385cec63309e896142149ce9dcfc830b120ab82d63ae7bdf48246ce4bccdc` |

```sh
out=$(mktemp -d)
gh release download 2026.12.13 -R AUCOHL/DFFRAM -p merged-artifacts.tgz -D "$out"
tar -xzf "$out/merged-artifacts.tgz" -C "$out" artifacts/merged-artifacts/256x32_DEFAULT
tar -xJf benchmarks/orram/receiver-layouts/RAM256_1RW1R-views.tar.xz -C "$out"
single="$out/artifacts/merged-artifacts/256x32_DEFAULT"
dual="$out/RAM256_1RW1R"
(cd "$single" && shasum -a 256 -c SHA256SUMS)
(cd "$dual" && shasum -a 256 -c SHA256SUMS)
cat benchmarks/1024x32/DFFRAM1024x32_1RW_banked.v "$single/nl/RAM256.nl.v" > "$out/single.v"
cat benchmarks/1024x32/DFFRAM1024x32_1RW1R_banked.v "$dual/nl/RAM256_1RW1R.nl.v" > "$out/dual.v"
make -C verification gate-level WORDS=1024 VARIANT=DEFAULT MASK_PASSES=16 \
  X32_TOP=DFFRAM1024x32_1RW_banked GATE_NETLIST="$out/single.v"
make -C verification gate-level WORDS=1024 VARIANT=1RW1R \
  X32_TOP=DFFRAM1024x32_1RW1R_banked GATE_NETLIST="$out/dual.v"
cells="$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
iverilog -g2012 -DFUNCTIONAL -DRAM_TOP=DFFRAM1024x32_1RW1R_banked -I "$cells" \
  -s dual_port_activity -Pdual_port_activity.WORDS=1024 -o "$out/workload.vvp" \
  "$cells/primitives.v" benchmarks/orram/dual_port_activity.v "$out/dual.v"
(cd "$out" && vvp workload.vvp)
```

For the OpenRAM workload, use Verilator and the catalog model. With the GF180 PDK enabled under `PDK_ROOT`, the foundry test uses Icarus.

```sh
sky="$PDK_ROOT/sky130A/libs.ref/sky130_sram_macros"
verilator --binary --timing -Wno-fatal --top-module dual_port_activity -GWORDS=1024 \
  -DOPENRAM -DRAM_TOP=openram_1024x32_banked --Mdir "$out/obj" \
  benchmarks/orram/dual_port_activity.v benchmarks/1024x32/openram_1024x32_banked.v \
  "$sky/verilog/sky130_sram_2kbyte_1rw1r_32x512_8.v"
(cd "$out" && obj/Vdual_port_activity)
make -C verification gf180-foundry-x32 WORDS=1024
```

To reproduce the single-port ORRAM gate test, use the OpenROAD version above. Unset `ORRAM_STORAGE` to exercise automatic latch selection. Use column mux 1 or 2 to exercise the other positive-latch cases. The dual-port command uses the same placement flow and the workload scoreboard.

```sh
export WORDS=1024 BITS=32 READ_PORTS=0 COLUMN_MUX=4 USE_LATCH=1
export ORRAM_STORAGE=sky130_fd_sc_hd__dlxtp_1 PLACED_NETLIST="$out/placed.v"
openroad -threads 2 -no_init -exit benchmarks/orram/outline.tcl
cells="$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
iverilog -g2012 -DFUNCTIONAL -I "$cells" -s orram_single_retention -o "$out/retention.vvp" \
  "$cells/primitives.v" benchmarks/1024x32/orram_single_retention.v "$out/placed.v"
vvp "$out/retention.vvp"
sh benchmarks/orram/check_orram_gates.sh 1024 1 positive "$out/orram-dual-mux1"
```
