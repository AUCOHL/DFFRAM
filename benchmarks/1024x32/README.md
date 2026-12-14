# 1024 × 32 RAM (4 KiB)

Each memory holds 32,768 bits, takes a 10-bit word address and has four byte-write enables. Native SKY130 DFFRAM passed RTL simulation on main as both `RAM1024` (1RW) and `RAM1024_1RW1R` (one read/write port and one independent read port). The monolithic 1RW byte-local build reached GDS, LEF, Liberty and SDF. Antenna and electrical limits remain open. Release 2026.12.13 goes up to 256 × 32 on SKY130. [1RW CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421193) · [1RW1R CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299/job/151165421172) · [Release](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.13)

## Monolithic 1RW post-layout results

| SKY130 HD 1024 × 32 | Byte-local baseline | Enable port beside its buffer | Receiver repairs and seven relocated ports |
| --- | ---: | ---: | ---: |
| Routed die, µm | 368.46 × 2790.72 | 368.46 × 2790.72 | 368.46 × 2790.72 |
| Area, mm² / density, bits/mm² | 1.028269 / 31,867 | 1.028269 / 31,867 | 1.028269 / 31,867 |
| Independently checked routing DRC markers | 0 | 0 | 0 |
| Signal connectivity | Fully routed | Fully routed | Fully routed |
| Extracted TT setup-limited period, ns | 22.37854 | 18.23151 | 18.23926 |
| Setup / hold slack at 16.5 ns, ns | −2.937363 / +1.525081 | −0.951883 / +1.531708 | −0.952983 / +1.531776 |
| TT workload power at 16.5 ns, mW | 64.03738 | 64.03047 | 63.94595 |
| Nominal antenna violations, nets / pins | 379 / 514 | 378 / 513 | 290 / 415 |
| Nets / pins above 2× | 143 / 150 | 143 / 150 | 19 / 19 |
| Largest antenna ratio / limit | 27.715725× | 27.715725× | 26.017925× |

The baseline has 3,403,816 µm of signal wire and 534,363 vias. The producer used OpenROAD `edf00dff99`. OpenROAD `93e80ffb10` reopened the DEF, confirmed connectivity and measured the same zero routing DRC count. Both stream-outs passed their geometric XOR. On the worst antenna net, bank 3's read mux drives input A3 of the 512-word mux on bit 4. OpenROAD measured 11,086.29 against a met4 limit of 400. [Cell area breakdown](./routed-cell-areas.csv)

RTL and the producer's exact routed netlist each passed all 16 byte-write masks at every address and the ten address-bit checks. The independent export passed a second simulation with 384 checked reads and 128 masked writes in 512 cycles. The routed producer netlist SHA-256 is `31783fa2e57dad1f40cbae204538450517edac1ff3baff9d1a469fc4a41b538a`. All three geometries export the same independent gate-netlist SHA-256, `98d48a3bda480328a507274dd90ead075477590d5667738f5a76e49465d077e2`. [Directed tests](../../verification/tests) · [Workload](./single_port_activity.v)

The producer wrote three extracted SPEFs, nine Liberty models and nine SDFs. Standalone OpenSTA read all nine SDFs against the producer's routed gates. In each corner, 255,848 of 255,848 interconnect arcs and 116,895 of 116,895 timing checks were annotated. The SDFs cover 140,703 of 210,335 cell delay arcs. [SDF check](../../verification/check_sdf.tcl)

DFFRAM's release validator checked the finished product directory and matched 80 signal pins, the outline and the top name across LEF, DEF, routed gate netlists, nine Liberty models and three GDS files. Full Magic DRC reported zero violations. Netgen matched the extracted circuit uniquely with zero device, net, pin or property differences. The SKY130 KLayout deck with FEOL, BEOL and off-grid checks enabled and SRAM exclusions disabled found **zero markers** in the byte-local DFFRAM GDS and **1,300 markers** in the fresh OpenRAM GDS. The DFFRAM baseline's setup-limited period ranged from **15.898 ns** at fast/minimum RC to **39.005 ns** at slow/maximum RC. Hold slack was positive at all nine matched corners. One corner met setup at 16.5 ns. [Corner-by-corner results](./routed-corners.csv) · [Verification counts and view hashes](./routed-verification.json)

All three DFFRAM estimates use nominal extracted RC, 1.80 V, 25 °C, 3.3 ns input and output delays, 0.25 ns clock uncertainty and 0.0334 pF output load. Power uses per-driver activity for 34,816 tristate drivers. The baseline had 31,839 slew and 28,059 capacitance violations at TT. Its limiting path starts at `EN0` and ends at a byte write clock gate. Moving the east-side port from y = 88.74 to 2435.42 µm shortened its wire from 2765.28 to 25.58 µm. The enable-only route has 31,836 slew and 28,059 capacitance violations. The third column combines the receiver repairs with relocating that enable and six read data ports. Its corresponding counts are 31,833 and 28,054. [Exact two-hunk enable-port change](./enable-route.patch) · [Measurement script](./measure_single.sh) · [Timing and workload constraints](./single_port.sdc)

On the byte-local detailed route, the first pass of met5 jumpers reduced the nets above 2× from 143 to 39 and raised the worst ratio from 27.716× to 40.579×. Selecting independently measured repairs per net brought those figures to 22 nets and 26.018×. Four receiver-access bridges then reduced the count to **19 nets and 19 pins above 2×**, with a **26.018×** peak. The resulting DEF passed independent connectivity and routing DRC checks. Applying the published patch to the baseline reproduces that DEF byte for byte. [Detailed-route results and hashes](./routed-antenna.csv) · [Exact antenna repair](./antenna-access.patch) · [Combined port and route update](./antenna-ports.patch) · [Jumper generation](../orram/antenna_jumpers.py)

The antenna patch changed the wiring of 138 of the 62,622 signal nets. For example, the read mux input A2 on bit 21 of a 128-word bank measured **6.8262×** the met4 limit. Two via stacks connect its met2 access wire across **3.40 µm of met5**. During met4 etching, the gate is isolated from the long branch until met5 makes the connection. OpenROAD reported zero antenna flags on that net after the edit. The port patch changed seven other signal nets. The combined routed gates passed all 16,384 masked writes and readbacks and all ten address-bit checks. [Bridge geometry](./antenna-access.patch#L1021-L1030) · [SKY130 antenna rules](https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html#antenna-rules)

Seventeen of the 19 remaining nets drive a read mux and already have one diode on the signal net. The Manhattan distance between the receiver and diode placement origins ranges from 177.34 to 1,796.12 µm, with a median of 894.08 µm. On the worst met4 net the separation is 852.82 µm. These measurements identify the mux inputs to target when placing diodes beside their receivers. The other two nets drive a clock buffer and a decoder gate. [All 19 receivers, routed wirelengths, diode coordinates and ratios](./antenna-remaining.csv)

On the baseline, 618 signal nets use met5. The siPath SKY130 embedded importer rejected this DEF because it reserves met5 for parent routing. The same routing-layer check accepted the released 256 × 32 1RW child as met4. Four such children passed the banked 4 KiB gate simulation. Parent physical implementation remains open. [siPath importer](https://github.com/shalan/sipath/blob/main/plugins/dffram/sipath_dffram/import_run.py) · [Verified banked wrapper](./DFFRAM1024x32_1RW_banked.v)

### Compiler feedback results

The compiler now accepts `--pin-placement wirelength`, `--antenna-feedback MULTIPLE` and `--propose-jumpers`. The first option places the macro pins after the standard cells. The second reports the detailed wires and produces a receiver map for a subsequent build. The third generates a candidate DEF within the configured signal-layer ceiling. These experiments used SKY130A HD, LibreLane 2.4.2, OpenROAD `edf00dff99`, four detailed-routing threads and PDK `8afc8346`. The independent checker used OpenROAD `93e80ffb10`. [Two-pass commands and output paths](../../docs/Usage.md#pin-placement-and-detailed-route-antenna-feedback) · [Measurements, verification and layout hashes](../orram/compiler-feedback.csv)

| Test | Signal nets above 2× | Worst measured / allowed | Verification |
| --- | ---: | ---: | --- |
| 128 × 32 1RW1R, wirelength-driven pins | 3 | 3.42265× | Routed gates, routing DRC, Magic DRC, XOR and LVS passed |
| Same design, three existing diodes moved beside the flagged receivers | 4 | 2.99380× | Same checks passed |
| Same placement, four proposed jumps capped at met4 | **0** | **1.77475×** | Reopened connectivity and routing DRC, full Magic and KLayout GDS DRC, stream-out XOR, LVS and routed gates passed |
| 1024 × 32 1RW, original detailed route | 143 | 27.715725× | Reopened connectivity, routing DRC, full GDS DRC, LVS and routed gates passed |
| Same 4 KiB route, 142 proposed jumps capped at met5 | 40 | 40.579375× | Reopened connectivity and routing DRC passed. The peak worsened |

The four-jumper 128 × 32 macro has 13 nets and 21 pins above nominal foundry limits. It occupies **149,611 µm²**, reaches an extracted TT setup period of **11.046 ns** and consumes an estimated **3.723 mW** on the 512-cycle, 16.5 ns workload. The registered ORRAM reference measured **185,265 µm², 11.875 ns and 4.264 mW** under the same conditions. The candidate met setup and hold at 16.5 ns in all nine corners. At TT, 8,848 slew checks and 8,208 capacitance checks still failed. Its routed gates passed the seven address-bit checks on both ports, 128 masked writes and 896 checked reads. [All nine extracted corners](../orram/compiler-feedback-corners.csv) · [Registered ORRAM reference and workload](../orram/receiver-diodes.csv)

On the fixed 1024 × 32 cell placement, switching from ordered to wirelength-driven pins reduced the Manhattan distance between `EN0` and its sole input buffer from **2,350.77 to 14.97 µm**. The sum of the 80 signal-port net bounding-box half-perimeters fell from 64,284.149 to 8,600.309 µm. Both measurements are **before routing**. Independently, feeding the original detailed route's 2× report into PlaceRAM identified 149 logic receivers and one diode terminal. The subsequent placement reused 126 diodes and added 23. All 149 abutted their target, shared its signal net and had all four supply pins connected. This placement reached power-grid generation. The 19-net result above comes from the earlier per-net route selection and port edits. [Routed comparisons](./routed-antenna.csv) · [Remaining receivers](./antenna-remaining.csv)

At 32 × 32 1RW, ordered and wirelength-driven pins used the same 32,969 µm² die. Detailed signal wirelength fell from 74,709 to 71,079 µm and the peak antenna ratio fell from 2.9201× to 1.602725×. A second build using four receiver diodes reached 1.2553× on 33,012 µm². All three passed routing DRC, Magic DRC, stream-out XOR, LVS and the 512 masked writes and readbacks. [Per-layout checks](../orram/compiler-feedback.csv)

### DFFRAM and native ORRAM after detailed routing

| SKY130 HD, 1024 × 32, four byte-write enables | DFFRAM byte-local | ORRAM positive latch, column mux 4 |
| --- | ---: | ---: |
| Routed area, mm² | 1.028269 | 1.014591 |
| Routed density, bits/mm² | 31,867 | 32,297 |
| Signal wire, µm | 3,403,817 | 2,434,485 |
| Signal vias | 534,363 | 453,630 |
| Producer routing violations | 0 | 0 |
| Independent routing DRC markers after DEF import | 0 | 85 |
| Full KLayout GDS DRC markers, original DEF export | 0 | 85 |
| Nominal antenna violations, nets / pins | 379 / 514 | 122 / 166 |
| Nets / pins above 2× | 143 / 150 | 25 / 25 |
| Largest antenna ratio / limit | 27.715725× | 3.899300× |
| TT setup-limited period, ns | 22.37854 | 37.26135 |
| Setup / hold slack at 16.5 ns, ns | −2.93736 / +1.52508 | −20.75772 / −14.94037 |
| TT workload power, mW | 64.03738 | 43.47954 |
| Clock group within that power, mW | 36.94074 | 13.18117 |
| Extracted clock port load, pF | 0.394894 | 18.901613 |
| Slew / capacitance violations at TT | 31,839 / 28,059 | 117,850 / 34,104 |

OpenRCX extracted the detailed routes with the same nominal SKY130 rules. OpenSTA used the same TT library, 16.5 ns clock, parent I/O assumptions and 512-cycle workload. Both gate netlists passed 384 checked reads and 128 masked writes. Each tristate output received its own selected-driver activity. Both producers reported a connected route. DFFRAM had a **39.9% shorter setup period**, **1.35% larger die** and **47.3% higher workload power**. Power is the estimated macro power at a common clock. A negative hold slack persists in ORRAM at its longer setup-limited period. [Detailed-route PPA and view hashes](./routed-ppa.csv) · [Parent constraints](./single_port.sdc) · [Activity workload](./single_port_activity.v)

DFFRAM had a shorter setup period at **all nine** matched process, voltage, temperature and RC combinations. Its setup-limited periods spanned **15.898–39.005 ns** and its hold slack was positive at all nine. ORRAM spanned **24.549–57.059 ns**, with hold slack from **−23.394 to −8.206 ns**. At 16.5 ns, DFFRAM met setup in one corner and ORRAM in zero. [All 18 setup, hold and electrical measurements](./routed-corners.csv)

DFFRAM registers its output. Its limiting setup path runs from the enable port to a byte write clock gate. ORRAM's read output is combinational. Its limiting path runs from a storage latch through a tristate driver and read mux to the output. The ORRAM path report assigned 20.93 ns to propagated clock arrival at the launching latch. The clock group accounts for 57.7% of DFFRAM's workload power and 30.3% of ORRAM's. ORRAM's extraction covered 47,710 nets. DFFRAM's only 257 unannotated driver pins are unused high outputs of tie-low cells. [Timing, electrical counts and power](./routed-ppa.csv)

The positive-latch ORRAM producer netlist passed full-word retention and all 16,384 masked writes and readbacks. Its native OpenDB passed an independent routing DRC. Exporting with its default 100 DEF units per µm introduced 85 spacing markers, 84 on li1 and one on met1. Both OpenROAD and the full KLayout GDS deck found them. Exporting the same database at 1,000 DEF units per µm preserved the original routing. **Both independent DEF routing DRC and full KLayout GDS DRC then reported zero markers.** The placement check also identified blocked routing layers on 1,536 ORRAM byte clock gates. On the default DEF, the worst antenna ratio was 1,559.72 against a met1 limit of 400 on the write select for word 194. [ORRAM physical and gate verification](./orram-routed-verification.json) · [Retention and mask test](./orram_single_retention.v)

To match native ORRAM's macro power at this workload, DFFRAM would need to save **20.558 mW**. The clock-group difference alone is **23.760 mW**. DFFRAM's clock input drives one buffer and its internal clock group switches 24.978 mW. ORRAM's clock input drives 4,096 byte gates and one inverter directly. The table's clock port loads combine nominal SPEF capacitance and TT Liberty input pin capacitances. An integrated parent pays the cost of driving that port. [Extracted power breakdown and clock loading](./routed-ppa.csv)

ORRAM's built-in report printed a maximum path delay of 24.176 ns, a minimum path delay of 0.047 ns and 8.107 mW at a 24.176 ns clock. Its Tcl command estimates global-routing parasitics, then uses the maximum path delay to set the clock for its power estimate. The table above uses extracted parasitics and workload activity for both designs. Extracting ORRAM a second time from its default DEF reproduced the 37.261 ns TT period and gave 43.47936 mW. [Native ORRAM timing and power report](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.tcl#L575-L584) · [Matched extraction and measurement](./measure_single.sh)

### DFFRAM and ORRAM with global-route parasitics

| TT, 16.5 ns workload | DFFRAM byte-local | Native ORRAM, positive latch, mux 4 |
| --- | ---: | ---: |
| Macro area, mm² | 1.028269 | 1.014591 |
| Setup-limited period, ns | 14.46429 | 27.55652 |
| Setup / hold slack at 16.5 ns, ns | +1.020964 / +2.338001 | −11.052983 / −4.795032 |
| Workload power, mW | 48.60895 | 38.55670 |
| Estimated signal wire, µm | 4,295,146 | 3,009,815 |

Both estimates use OpenROAD `93e80ffb10`, nominal global-route parasitics, the same parent constraints and the same 512-cycle workload. Both routes had zero global overflow and both gate models passed 384 read checks and 128 masked writes. DFFRAM had a 47.5% shorter estimated setup period. ORRAM had lower estimated power and a smaller die. Its nominal placement check flagged blocked routing layers on 1,536 clock-gate instances. ORRAM has a combinational read output and DFFRAM a registered output. The limiting setup path on both designs was a write control path. [Matched timing, power, gate netlist hashes and verification](./global-ppa.csv)

OpenSTA attributed 26.031 mW of DFFRAM's estimate to the clock group, compared with 9.412 mW for ORRAM. The input loads matter for a parent design. DFFRAM's clock port drives one buffer with a combined 0.145 pF of pin and wire capacitance. ORRAM's clock port drives 4,096 byte clock gates and one inverter, totaling 18.618 pF. These loads combine the nominal SPEF wire capacitance with the TT Liberty pin capacitances. In the extracted DFFRAM baseline, the clock group accounted for 36.941 mW, or 57.7% of macro power. [Clock loads and group power](./global-ppa.csv)

Both in-memory databases use 1,000 coordinate units per µm. The global router's wirelength message divides by the DEF units, which are 1,000 for DFFRAM and 100 for native ORRAM. The ORRAM message printed 30,098,145. Converting from its DEF scale gives 3,009,814.5 µm at the precision of that message. The detailed-route table sums actual segments in each DEF's declared units. [Global router calculation](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/grt/src/GlobalRouter.cpp#L5024-L5049) · [Global-route harness](./global_timing.tcl)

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
mkdir enable antenna combined
patch -l -s -o enable/ram.def ram.def < "$bench/1024x32/enable-route.patch"
patch -s -o antenna/ram.def ram.def < "$bench/1024x32/antenna-access.patch"
patch -l -s -o combined/ram.def antenna/ram.def < "$bench/1024x32/antenna-ports.patch"
```

For the native ORRAM detailed route, use the same pinned OpenROAD and PDK, starting in an empty directory. The producer writes the database and gates consumed by the extraction. These commands use the positive latch and run all 16 masks on every address.

```sh
export WORDS=1024 BITS=32 READ_PORTS=0 COLUMN_MUX=4 USE_LATCH=1
export ORRAM_STORAGE=sky130_fd_sc_hd__dlxtp_1 ROUTED_LEF="$PWD/ram.lef" ROUTED_PREFIX="$PWD/ram"
openroad -threads 2 -no_init -exit "$bench/orram/outline.tcl" > native.log
cells="$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
iverilog -g2012 -DFUNCTIONAL -I "$cells" -s orram_single_retention \
  -Porram_single_retention.MASK_PASSES=16 -o masks.vvp "$cells/primitives.v" \
  "$bench/1024x32/orram_single_retention.v" ram.v
vvp masks.vvp
sh "$bench/1024x32/measure_single.sh" orram "$PWD" measured
```

To preserve the native routing coordinates when writing an ORRAM DEF, use the technology database scale before exporting the same ODB.

```tcl
read_db ram.odb
set block [ord::get_db_block]
set tech [[ord::get_db] getTech]
$block setDefUnits [$tech getDbUnitsPerMicron]
write_def ram-precision.def
```

For the matched global estimates, set `TOP=RAM1024` and `PLACED_DEF` to the byte-local post-PDN DEF. For native ORRAM, run the same commands in a separate directory with `TOP=RAM1024x32`. The harness selects the passing positive latch and mux 4 and stops at global routing.

```sh
export TOP SDC="$bench/1024x32/single_port.sdc"
openroad -threads 2 -no_init -exit "$bench/1024x32/global_timing.tcl" > global.log
cells="$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
set --
if [ "$TOP" = RAM1024x32 ]; then set -- -DORRAM; fi
iverilog -g2012 -DFUNCTIONAL "$@" "-DRAM_TOP=$TOP" -I "$cells" -s single_port_activity \
  -o workload.vvp "$cells/primitives.v" "$bench/1024x32/single_port_activity.v" ram.v
vvp workload.vvp
python3 "$bench/orram/tristate_activity.py" ram.v activity.vcd drivers.tsv
NETLIST="$PWD/ram.v" SPEF="$PWD/global.spef" PVT=tt_025C_1v80 SWEEP_SETUP_PERIOD=1 \
  ACTIVITY_VCD="$PWD/activity.vcd" TRISTATE_ACTIVITY="$PWD/drivers.tsv" ACTIVITY_SCOPE=single_port_activity/dut \
  openroad -threads 1 -no_init -exit "$bench/orram/sta_from_spef.tcl" > tt.log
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
