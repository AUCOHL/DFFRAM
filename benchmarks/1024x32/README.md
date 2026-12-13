# 1024 × 32 RAM (4 KiB)

Each memory holds 32,768 bits, takes a 10-bit word address and has four byte-write enables. Native SKY130 DFFRAM passed RTL simulation on main as both `RAM1024` (1RW) and `RAM1024_1RW1R` (one read/write port and one independent read port). Release 2026.12.13 goes up to 256 × 32 on SKY130. A single 1024 × 32 DFFRAM GDS, LEF and characterized Liberty bundle is still open. [1RW CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421193) · [1RW1R CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421172) · [Release](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.13)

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

On DFFRAM main `03fa75b`, OpenROAD verified 32,768 legally placed latch bits in both one- and two-word-row arrangements. The native RTL passed 16,384 masked writes and readbacks, plus the registered-read check on every address bit. The synthesized gate netlist passed the 512-cycle single-port workload with 384 read checks and 128 masked writes. In the latch design the byte enables and address select the write gate before the falling edge. Changing the write controls only after that edge failed the gate-level workload. The reported stimulus sets them in the preceding high phase. [Placement check](../../verification/check_word_rows.tcl) · [Single-port workload](./single_port_activity.v)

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

## Native OpenRAM 1RW layout

The SKY130 OpenRAM compiler generated a 1024 × 32 1RW layout with byte writes and automatic words per row. Its LEF and GDS placement boundary both measure **809.115 × 351.290 µm**, or **0.284234 mm² and 115,285 bits/mm²**. The template includes one spare row and column. The tests tie the spare inputs low and use the 32 ordinary data bits. The behavioral model passed masked writes and readbacks at every address and the seeded 512-cycle workload. [Compiler configuration](../openram/sky130_1rw.py) · [Mask test](../x32_mask_test.v) · [Single-port workload](./single_port_activity.v)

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
