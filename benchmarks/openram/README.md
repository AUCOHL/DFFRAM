# OpenRAM on SKY130 at 128 × 32 and 256 × 32

These 512 B and 1 KiB SRAMs have one read/write port, one independent read port and four byte-write enables. DFFRAM and ORRAM store bits in standard cells. OpenRAM uses custom SRAM bitcells and peripheral circuits. The comparison uses actual layout dimensions for all three compilers. [OpenRAM measurements and GDS hashes](./results.csv) · [DFFRAM local read trees and registered ORRAM](../orram/local-read/README.md) · [OpenRAM SKY130 macro catalog](https://github.com/VLSIDA/sky130_sram_macros/tree/965df150c754fe2b3f93a0bd1f9883eb114279b2)

| OpenRAM top | Words × bits | GDS boundary (µm) | Area (µm²) | Bits/mm² | Area below DFFRAM | TT parent setup period (ns) | TT model power (mW) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `sky130_sram_512byte_1rw1r_32x128_8`, generated | 128 × 32 | 478.970 × 277.500 | 132,914.18 | 30,817 | 20.2% | 8.054 | Invalid |
| `sky130_sram_1kbyte_1rw1r_32x256_8`, published | 256 × 32 | 479.780 × 397.500 | 190,712.55 | 42,955 | 42.5% | 8.139 | 2.334 |
| `sram_1rw1r_32_256_8_sky130`, published | 256 × 32 | 376.480 × 446.235 | 167,998.55 | 48,762 | 49.3% | 8.356 | 4.624 |

The two 1 KiB layouts are separate published designs. Measurements use the GDS and LEF distributed by open_pdks `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`. Each top-level GDS placement boundary (layer 235, datatype 4) matches the LEF `SIZE`. In the smaller 1 KiB design other GDS geometry extends to 377.100 × 447.140 µm. Using that full envelope gives 168,616.49 µm². Density is stored bits divided by placement area. [479.780 µm layout](https://github.com/VLSIDA/sky130_sram_macros/tree/965df150c754fe2b3f93a0bd1f9883eb114279b2/sky130_sram_1kbyte_1rw1r_32x256_8) · [376.480 µm layout](https://github.com/VLSIDA/sky130_sram_macros/tree/965df150c754fe2b3f93a0bd1f9883eb114279b2/sram_1rw1r_32_256_8_sky130)

### Functional and physical verification

All three OpenRAM **behavioral Verilog models** passed the same seeded 512-cycle workload as the DFFRAM and registered ORRAM **routed netlists**. After initialization it checks 896 reads and issues 128 masked writes at a 16.5 ns clock. Both ports are enabled and the two addresses differ. OpenRAM captures inputs on the rising edge, then produces read data after the falling edge. DFFRAM and registered ORRAM return rising-edge registered outputs and support independent enables. The OpenRAM test samples each model after its specified output update. Its behavioral `DELAY=3` is an arbitrary simulation delay. [Shared testbench](../orram/dual_port_activity.v) · [DFFRAM/ORRAM gate verification](../orram/receiver-diodes.md)

KLayout reported **zero markers on both published 1 KiB GDS files** and **26 on the generated 512 B GDS**. All three used the open_pdks `sky130A_mr.drc` deck with FEOL, BEOL and off-grid checks enabled and SRAM exclusion disabled. The 512 B markers comprise 21 `psdm.1`, four `nwell.6` and one `m2.2`. The 512 B layout is a benchmark build. This audit covers Verilog behavior, GDS/LEF boundaries and this DRC run. Transistor-level equivalence and extracted SPICE characterization remain open.

### Timing and power

The OpenSTA parent uses both port clocks in phase. The setup sweep uses the same 3.3 ns input and output delays, 0.25 ns clock uncertainty, 0.15 ns clock slew and 0.0334 pF output loads as the DFFRAM/ORRAM sweep. The OpenRAM critical path launches on the falling edge and ends at a rising-edge parent output constraint. The Liberty internal minimum periods for the three rows are 1.630, 1.791 and 0.119 ns respectively. Those numbers exclude the parent I/O budget. The common slew and output load exceed the final OpenRAM table indices (0.040 ns and 0.02756 pF), so the reported parent periods include extrapolation. [Common constraints](../orram/dual_port.sdc) · [Period sweep](../orram/setup_period.tcl)

Both published OpenRAM build logs identify their characterization as analytical. OpenSTA annotated all 121 wrapper port bits from the workload VCD for the 1 KiB macros. It reported internal power plus leakage and zero output switching power for these leaves. The generated 512 B Liberty writes `2.723052e+10` into clock internal-power tables, producing an implausible 6.60 MW result in the same harness. Its power is excluded. DFFRAM and ORRAM use cell models and extracted interconnect. The area comparison is directly measured. Ranking timing and power on equal terms still requires extracted OpenRAM characterization under these loads and a common output-valid contract. [1 KiB generation log](https://github.com/VLSIDA/sky130_sram_macros/blob/965df150c754fe2b3f93a0bd1f9883eb114279b2/sky130_sram_1kbyte_1rw1r_32x256_8/sky130_sram_1kbyte_1rw1r_32x256_8.log) · [Alternate 1 KiB generation log](https://github.com/VLSIDA/sky130_sram_macros/blob/965df150c754fe2b3f93a0bd1f9883eb114279b2/sram_1rw1r_32_256_8_sky130/sram_1rw1r_32_256_8_sky130.log)

### Reproduce

From the DFFRAM checkout, with the pinned SKY130A PDK, Verilator (tested with 5.050) and OpenSTA (3.1.0), run the two published models. The output directory for each macro contains the simulation log, VCD and timing/power report.

```sh
export PDK_ROOT=/absolute/path/to/pdks
macros="$PDK_ROOT/sky130A/libs.ref/sky130_sram_macros"
for top in sky130_sram_1kbyte_1rw1r_32x256_8 sram_1rw1r_32_256_8_sky130; do
  sh benchmarks/openram/measure.sh 256 "$top" "$macros/verilog/$top.v" \
    "$macros/lib/${top}_TT_1p8V_25C.lib" "results/$top"
done
```

For 512 B, install OpenRAM at `2f7b3866418ac1ce17ad959207a1489033d8c577` with its SKY130 bitcell library at `fc63b12883b4bf458ee8c756ba64c37063e1ffb9`. Run the following with that compiler's Python environment and technology setup. The configuration selects a routed supply ring and analytical TT Liberty. [Compiler setup](https://github.com/VLSIDA/OpenRAM/blob/2f7b3866418ac1ce17ad959207a1489033d8c577/docs/source/basic_setup.md) · [512 B configuration](./sky130_128x32.py)

```sh
python3 "$OPENRAM_HOME/../sram_compiler.py" benchmarks/openram/sky130_128x32.py
top=sky130_sram_512byte_1rw1r_32x128_8
sh benchmarks/openram/measure.sh 128 "$top" "layout128/$top.v" \
  "layout128/${top}_TT_1p8V_25C.lib" "results/$top"
klayout -b -r "$PDK_ROOT/sky130A/libs.tech/klayout/drc/sky130A_mr.drc" \
  -rd "input=layout128/$top.gds" -rd "top_cell=$top" -rd report=drc.xml \
  -rd feol=true -rd beol=true -rd offgrid=true -rd sram_exclude=false
```

### Single-port (1RW)

For designs that only need one address per cycle, the **single-port** comparison uses the same 32 data bits, four byte-write enables and requested depth. The OpenRAM configuration includes the official SKY130 1RW template's one spare row and one spare column. The scoreboard holds the spare address, data and write-enable bits at zero. Every ordinary word passed readback with all 16 masks represented. The results below compare the physical footprint. Native ORRAM provides combinational reads, DFFRAM provides registered reads and OpenRAM produces read data after the falling clock edge. [Single-port DFFRAM and ORRAM results](../orram/x32.md) · [OpenRAM 1RW template](https://github.com/VLSIDA/OpenRAM/blob/2f7b3866418ac1ce17ad959207a1489033d8c577/macros/sram_configs/sky130_sram_1kbyte_1rw_32x256_8.py)

| 1RW memory | 128 × 32 bits/mm² | 256 × 32 bits/mm² |
| --- | ---: | ---: |
| DFFRAM, downloadable 2026.12.12r2 default | 18,994 | 18,735 |
| DFFRAM, routed byte-local placement | 31,636 | 31,841 |
| ORRAM, highest measured native routed density | 31,399 | 31,674 |
| OpenRAM, generated | 42,780 (one word/row) or 47,434 (four words/row) | 76,355 (automatic organization) |

The 128-word OpenRAM GDS boundaries are 311.760 × 307.115 µm and 473.965 × 182.190 µm, respectively. The automatic 128-word organization stopped with a cyclic dependency in channel routing. At 256 words the automatic organization produced a 480.995 × 223.055 µm boundary. All three match their LEFs. The same KLayout check reported 138, 657 and 657 markers, respectively. These single-port OpenRAM runs establish physical area and behavioral read/write results. The released default DFFRAM LEFs measure 410.780 × 524.960 µm and 820.180 × 533.120 µm. [Single-port data and GDS hashes](./single-port.csv) · [DFFRAM release archive](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.12r2)

To reproduce the smaller 128-word OpenRAM area, run the following from the DFFRAM checkout. Set `OPENRAM_WORDS_PER_ROW=1` for the other 128-word organization. For 256 words, set `OPENRAM_WORDS=256` and unset `OPENRAM_WORDS_PER_ROW`. [Configuration](./sky130_1rw.py) · [Testbench](../x32_mask_test.v)

```sh
export OPENRAM_WORDS=128 OPENRAM_WORDS_PER_ROW=4
python3 "$OPENRAM_HOME/../sram_compiler.py" benchmarks/openram/sky130_1rw.py
top="sky130_sram_1rw_32x${OPENRAM_WORDS}_8"
dir="single-${OPENRAM_WORDS}x32-${OPENRAM_WORDS_PER_ROW:-auto}"
verilator --binary --timing --timescale 1ns/1ps -Wno-fatal --top-module x32_mask_test \
  -DOPENRAM_1RW "-DRAM_TOP=$top" "-GWORDS=$OPENRAM_WORDS" \
  --Mdir "$dir/obj_dir" benchmarks/x32_mask_test.v "$dir/$top.v"
"$dir/obj_dir/Vx32_mask_test"
```
