# DFFRAM Compiler

DFFRAM builds RAMs with byte-write enables and register files from standard-cell latches or flip-flops. Its placer arranges the storage and control cells, and OpenROAD routes the macro. You can compile a size from source or use a pregenerated hard macro in a parent design. [Compiler setup](./docs/Usage.md) · [Latest SKY130 macro release](https://github.com/AUCOHL/DFFRAM/releases/latest) · [Use with siPath](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md)

The compiler targets SKY130A and SKY130B with the high-density library, and has experimental native RAM ports for GF180MCU-D and IHP SG13G2. [Platform support and verification](#platform-support-status)

## Post-layout results

<a id="comparisons"></a>

The **128 × 32 (512 B)** and **256 × 32 (1 KiB)** SKY130 HD DFFRAMs each have a read/write port and an independent read port (1RW1R). Both ports have registered outputs and their own enables. Both routed macros have **zero detailed-routing and nominal antenna violations**. siPath still reports slew, capacitance and fanout violations on both.

| Words × bits | SKY130 1RW1R macro | Layout area (µm²) | Bits/mm² | TT setup-limited period (ns) | Workload power estimate (mW) | Peak antenna ratio / limit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | DFFRAM | 151,255 | 27,080 | 11.240 | 3.791 | 0.993325× |
| 128 × 32 | ORRAM | 185,265 | 22,109 | 11.875 | 4.264 | 1.658475× |
| 128 × 32 | OpenRAM, generated | 132,914 | 30,817 | 8.054† | Invalid model | Unmeasured |
| 256 × 32 | DFFRAM | 311,686 | 26,283 | 11.519 | 6.829 | 0.963000× |
| 256 × 32 | ORRAM | 365,513 | 22,412 | 17.774 | 8.449 | 1.671450× |
| 256 × 32 | OpenRAM, `sky130_sram_1kbyte…` | 190,713 | 42,955 | 8.139† | 2.334† | Unmeasured |
| 256 × 32 | OpenRAM, `sram_1rw1r_32_256…` | 167,999 | 48,762 | 8.356† | 4.624† | Unmeasured |

DFFRAM and the registered ORRAM reference use the same rising-edge interface. Their periods use extracted nominal RC at 1.80 V and 25 °C. Their power estimates use the same 512-cycle workload at 16.5 ns. At 1 KiB, DFFRAM uses **14.7% less area and 19.2% less estimated power than registered ORRAM**, with a **35.2% shorter typical period**. [Measured data](./benchmarks/orram/receiver-diodes.csv) · [Nine-corner timing and power](./benchmarks/orram/receiver-diodes.md#measured-results)

OpenRAM uses custom SRAM bitcells. Its physical macro footprints are **12.1% smaller than DFFRAM at 512 B** and **38.8% to 46.1% smaller at 1 KiB**. The LEF sizes match their GDS placement boundaries. All three OpenRAM behavioral models passed the workload. † OpenRAM samples addresses on the rising edge and launches read data on the falling edge. Its timing and power estimates use analytical Liberty models with the same parent constraints. The 512 B Liberty produced an unusable internal-power value. A common extracted timing and power comparison remains open. [OpenRAM measurements, DRC and reproduction](./benchmarks/openram/README.md)

### Verification

- **Logic.** Markus Scheck’s RAM32 wiring fix connects the second read port through the 16-word slices. Latch and flip-flop RTL, mapped gates and both final routed latch netlists passed. The directed test exercised every address on both ports. The workload checked 896 reads and issued 128 masked writes per size. [Original wiring fix](https://github.com/AUCOHL/DFFRAM/pull/194) · [Test results and netlist hashes](./benchmarks/orram/receiver-diodes.csv)
- **Layout and timing.** Both DFFRAMs passed KLayout and Magic DRC, stream-out XOR and Netgen LVS. Both met setup and hold at 16.5 ns in all nine process/RC corners. The separate siPath electrical checks record the remaining violations. [Corner data](./benchmarks/orram/receiver-diodes-corners.csv) · [siPath signoff results](./benchmarks/orram/receiver-diodes.md#importing-the-repaired-macro-in-sipath)
- **Antenna trade-off.** Placing diodes beside their receivers and adding short metal jumps produced the zero-violation layouts above. Smaller alternatives fit a 2× project ceiling, with peaks of 1.907425× at 128 words and 1.802700× at 256 words. Those alternatives retain nominal foundry flags. [Compact layout measurements](./benchmarks/orram/receiver-diodes.md#smaller-layouts-within-the-2-ceiling)

In the native ORRAM gate tests, automatic latch selection failed data retention on an independent read address. With a positive-transparent latch, column mux 1 passed and column muxes 2 and 4 returned unknown read bits. The registered reference above uses the passing latch and mux-1 configuration. [ORRAM gate tests and reproducer](./benchmarks/orram/1rw1r.md#orram-gate-level-verification)

For **single-port (1RW) RAM**, the byte-local DFFRAM placer achieved 31,636 and 31,841 routed bits/mm² at 128 × 32 and 256 × 32. The best native ORRAM layouts measured 31,399 and 31,674 bits/mm². Fresh OpenRAM 1RW layouts reached 47,434 and 76,355 bits/mm². The released default DFFRAM layouts have lower densities than the byte-local placement experiment. [Single-port OpenRAM results and release comparison](./benchmarks/openram/README.md#single-port-1rw) · [DFFRAM and ORRAM single-port benchmark](./benchmarks/orram/x32.md)

## Available macro sizes

| Port configuration | Available hardened sizes (words × bits) | Views |
| --- | --- | --- |
| SKY130 HD 1RW RAM | 32 × 8, 32 × 16, 32 × 32, 128 × 32, 256 × 8, 256 × 16, 256 × 32 | [Release 2026.12.13](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.13) |
| SKY130 HD 2R1W register file | 32 × 32 | [Same release archive](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.13) |
| SKY130 HD 1RW1R RAM, experimental | 128 × 32, 256 × 32 | [512 B bundle](./benchmarks/orram/receiver-layouts/RAM128_1RW1R-views.tar.xz?raw=1) · [1 KiB bundle](./benchmarks/orram/receiver-layouts/RAM256_1RW1R-views.tar.xz?raw=1) |
| IHP SG13G2 1RW RAM, experimental | 128 × 32, 256 × 32 | [512 B and 1 KiB bundles](./benchmarks/ihp/README.md#download-a-macro) |
| IHP SG13G2 1RW1R RAM, experimental | 128 × 32, 256 × 32 | [512 B and 1 KiB bundles](./benchmarks/ihp/README.md#download-a-macro) |

Each SKY130 release configuration includes GDS, LEF, gate netlists, Liberty, SDF, SDC, SPEF and SPICE. All 272 payload files matched the eight checksum manifests. The 1 KiB single-port LEF is `artifacts/merged-artifacts/256x32_DEFAULT/lef/RAM256.lef`. All 26 release CI jobs passed, including 14 RTL configurations, eight hardenings with OpenSTA SDF readback and the package check. [Download the release archive](https://github.com/AUCOHL/DFFRAM/releases/download/2026.12.13/merged-artifacts.tgz) · [Release CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49140807299)

Each experimental dual-port bundle contains GDS, LEF, DEF, gate netlists, SDC, extracted SPICE, three SPEFs, nine Liberty models and nine SDFs. The companion `macro.yaml` binds the views to siPath corners and records the electrical signoff result. [Contents, manifests and checksums](./benchmarks/orram/receiver-diodes.md#downloading-the-verified-macro-views)

The compiler supports depths of **8, 32, 128, 256, 512, 1024 and 2048 words**, and widths from **8 to 64 bits in steps of eight**, for both 1RW and 1RW1R. The largest x32 RAM is **2048 × 32 (8 KiB)**. The largest overall is **2048 × 64 (16 KiB)**. We elaborated the banked dual-port RTL at both maxima. Routed dual-port verification covers the two downloadable sizes above. [Supported shapes](./models/ram/config.yml) · [Elaboration and timing views](./benchmarks/orram/1rw1r.md#macro-timing-views)

The monolithic **1024 × 32 (4 KiB) SKY130 1RW** finished hardening at **31,867 routed bits/mm²**. RTL and the producer's routed gates passed all 16 byte masks at every address. Full Magic and KLayout DRC, stream-out XOR and Netgen LVS each reported zero errors. The baseline exceeds the 2× antenna target on 143 nets, with a 27.716× peak, and has slew and capacitance violations. The 4 KiB macro is experimental. [GDS, gate and nine-corner verification](./benchmarks/1024x32/README.md#monolithic-1rw-post-layout-results)

At 4 KiB, the routed DFFRAM and native ORRAM measured **1.02827 and 1.01459 mm²**. Under matched TT extraction and a 512-cycle workload, their setup-limited periods were **22.379 and 37.261 ns**, their hold slacks at 16.5 ns were **+1.525 and −14.940 ns**, and their estimated powers were **64.037 and 43.480 mW**. A revised DFFRAM route with receiver repairs and seven relocated ports reached **18.239 ns** and **63.946 mW** with zero routing DRC. Nineteen nets still exceeded 2×, with a 26.018× peak. The generated OpenRAM occupied **0.28423 mm²**. Its 8.271 ns period comes from analytical Liberty and the full GDS deck reported 1,300 markers. [Matched post-route PPA](./benchmarks/1024x32/README.md#dffram-and-native-orram-after-detailed-routing) · [OpenRAM generation and measurements](./benchmarks/1024x32/README.md#native-openram-1rw-layout)

The SKY130 HD 32 × 64 1RW1R latch layout meets the 0.75 ns maximum transition across nine extracted corners. Its worst measured slew is 0.743 ns. [64-bit macro measurements and reproduction](./benchmarks/sky130-x64/README.md)

## Installation and usage

From a checkout with Nix installed, build a 1 KiB single-port macro for SKY130 HD with the following commands.

```sh
nix develop
./dffram.py -p sky130A -s sky130_fd_sc_hd -b ram 256x32
```

For banked 1RW1R, add `-v 1RW1R --banked-dual-read`. The measured antenna repairs also use a receiver map and post-route metal jumps. [Installation and build options](./docs/Usage.md) · [Reproduce the repaired layouts](./benchmarks/orram/receiver-diodes.md#using-a-prior-route-to-place-diodes)

The compiler can also place macro pins using the placed cells, generate a diode map from detailed routing, and propose short metal jumps under the routing-layer ceiling. On a 128 × 32 1RW1R build, four proposed jumps brought the measured peak to **1.77475×**, with zero routing DRC markers. [Two-pass build example](./docs/Usage.md#pin-placement-and-detailed-route-antenna-feedback) · [Compiler measurements and verification](./benchmarks/1024x32/README.md#compiler-feedback-results)

### Use DFFRAM in siPath

The siPath plugin can build a DFFRAM child or import an existing routed run. To use the pregenerated SKY130 1 KiB dual-port macro, unpack its bundle and matching `macro.yaml`, instantiate `RAM256_1RW1R` in the parent RTL, and bind that instance to the views directory. Both sizes were placed in test parents with all nine Liberty corners. Using them for parent exploration requires `allow_failed_signoff: true` on that instance because of the recorded electrical violations. [Copyable parent RTL, YAML and download commands](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md#use-a-child-in-a-parent)

## Platform support status

| PDK | Standard-cell library | Compiler and macro status |
| --- | --- | --- |
| SKY130A | `sky130_fd_sc_hd` | Released hard macros, current hardening CI and verified x32 layouts. The original latch implementation has silicon history. |
| SKY130B | `sky130_fd_sc_hd` | Shares the SKY130A cell mapping. Earlier latch and flip-flop builds reached signoff. The current release and x32 measurements use SKY130A. |
| GF180MCU-D | `gf180mcu_fd_sc_mcu7t5v0` | Experimental. The 128 × 32 and 256 × 32 macros have RTL and routed 1RW1R gate verification. |
| IHP SG13G2 | `sg13g2_stdcell` | Experimental native 1RW and 1RW1R, with byte writes. RTL passed at 128 × 32 and 256 × 32 with latches and flip-flops. All four latch layouts passed detailed routing and routed-gate simulation. The 128 × 32 1RW layout has zero nominal antenna violations. All four meet the 2× antenna ceiling in OpenROAD. At 256 × 32 (1 KiB), the peaks are 1.315× for 1RW and 1.523× for 1RW1R. The standalone IHP deck flags metal fill and density. [Routed results and build instructions](./benchmarks/ihp/README.md) |

The siPath DFFRAM plugin supports SKY130A/B HD and the native IHP SG13G2 RAMs. The four released IHP bundles include a parent manifest with three Liberty corners and a CDL matched to the foundry cells. Build GF180 RAMs with the DFFRAM compiler directly. [IHP downloads and parent integration](./benchmarks/ihp/README.md#download-a-macro) · [Compiler platforms](./platforms/) · [Historical SKY130 qualification](https://github.com/AUCOHL/DFFRAM/blob/ba5268492ab1e6135329d571cf9724766233a230/Readme.md#platform-support-status) · [siPath plugin](https://github.com/shalan/sipath/tree/main/plugins/dffram)

**GF180MCU-D** has a 7-track DFFRAM implementation. Both 128 × 32 and 256 × 32 passed directed RTL with latches and flip-flops in both port configurations. Both 1RW1R latch macros passed routed gate simulation, detailed-routing DRC, Magic GDS DRC and cell-level LVS. They remain experimental. Peak antenna ratios are **3.42915× and 5.72445×**. Both miss extracted TT setup at 16.5 ns and have incomplete SDF pulse-width and minimum-period annotations. For a single port, the tested x32 wrapper instantiates four foundry SRAMs at either depth. OpenRAM lists experimental GF180 ROM support only. [GF180 layout, timing, power and verification](./benchmarks/gf180/README.md) · [GF180 single-port wrapper](./benchmarks/gf180/foundry_x32.v)

## Overview

The compiler arranges bytes into words and words into banks. PlaceRAM positions the storage and shared control cells. LibreLane runs the flow through routing, extraction and layout verification. [How PlaceRAM works](./docs/md/How%20PlaceRAM%20Works.md) · [Building-block diagrams](./docs/md/Building%20Block%20Diagrams.md) · [RAM and register-file interfaces](./docs/md/Specs.md)

<details>
<summary>Layout gallery and historical comparisons</summary>

![How the 32 × 32 flip-flop RAM is constructed](./docs/img/ram_ex.png)

[One byte](./docs/img/1x8.png) · [One 32-bit word](./docs/img/1x32.png) · [Eight words](./docs/img/8x32.png) · [32 words](./docs/img/32x32.png) · [8 KiB layout](./docs/img/8kb_layout.png)

In the original 32-bit comparison, **DFFRAM Compiler** uses PlaceRAM to place the structural RAM cells. **DFFRAM/OpenLane** feeds the structural RAM to OpenLane and uses OpenROAD’s general-purpose placer. **RTL/OpenLane** starts from behavioral Verilog, so synthesis also chooses the cells. All three use open-source tools. [Historical comparison table](https://github.com/AUCOHL/DFFRAM/blob/7f72ed4833fffdcdaeb95fccd442e4660ab28f6a/Readme.md#comparisons) · [2025 archive audit](./benchmarks/orram/README.md#prebuilt-release-views)

</details>

## File structure

| Path | Contents |
| --- | --- |
| [dffram.py](./dffram.py) and [the LibreLane flow](./librelane_plugin_dffram/flows.py) | Compiler entry point and hardening steps |
| [models](./models/) and [platforms](./platforms/) | Supported shapes, port variants and library-specific building blocks |
| [PlaceRAM](./librelane_plugin_dffram/scripts/odbpy/placeram/) | Structured standard-cell placer |
| [verification](./verification/) and [benchmarks/orram](./benchmarks/orram/) | RTL and gate tests, routed data, signoff reports and reproduction commands |

[Main branch CI](https://github.com/AUCOHL/DFFRAM/actions/workflows/main.yml?query=branch%3Amain) · [FOSSi community chat](https://fossi-chat.org)

## Acknowledgments

We thank Google for the gifts that funded the DFFRAM project.

## Copyright and licensing

Copyright ©2020-2026 The The American University in Cairo Open Hardware Lab

Licensed under the Apache License, Version 2.0 (the "Open Source License"); you
may not use this file except in compliance with the Open Source License. You may
obtain a copy of the Open Source License at the root of this repository (see the
file 'License') or at

> http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software distributed
under the Open Source License is distributed on an "AS IS" BASIS, WITHOUT
WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the Open
Source License for the specific language governing permissions and limitations
under the Open Source License.
