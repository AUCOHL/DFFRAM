<h1 align="center"> DFFRAM Compiler</h1>
<p align="center">
    <a href="https://opensource.org/licenses/Apache-2.0"><img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0"/></a>
    <img src="https://github.com/AUCOHL/DFFRAM/actions/workflows/main.yml/badge.svg?branch=main" alt="CI Status" />
    <a href="https://fossi-chat.org"><img src="https://img.shields.io/badge/Community-FOSSi%20Chat-1bb378?logo=element" alt="Invite to FOSSi Chat"/></a>
    <a href="https://github.com/psf/black"><img src="https://img.shields.io/badge/code%20style-black-000000.svg" alt="Code Style: Black"/></a>
</p>

Standard Cell Library based Memory Compiler using DFF/Latch cells.

# ✨ Installation & Usage

See [this document](./docs/Usage.md).

## Platform Support Status

| Configured Platform | Signoff-clean | Silicon-proven\* |
| - | - | - |
| `sky130A` (Latches) | Yes | Yes |
| `sky130A` (DFF) | Yes | No |
| `sky130B` (Latches/DFF) | Yes | No |
| `gf180mcuD` (Latches/DFF) | No\* (Hold violations in the Netlist) | No |

> \* Silicon proven does not imply that you should use it without whole-system,
> timing-annotated simulation to make sure that it works for your circuit.
>
> There may be design-specific complications that may render DFFRAM (and indeed
> the entire chip) unusable. Proceed with caution.

# Overview

The objective of this project is to develop a DFF/Latch-based RAM, Register File
and Cache custom compilation flow that utilizes standard cell libraries
following a standard ASIC (Application Specific Integrated Circuit)
implementation approach. Different views (HDL netlist, HDL functional models,
LEF, GDS, Timing, …) are all generated for a given size configuration.

The custom placer arranges storage and control cells according to the RAM
hierarchy. OpenROAD performs global and detailed routing. Utilization and
routing congestion depend on the macro shape and placement settings.
[SKY130 density and routing measurements](./benchmarks/orram/README.md)

The Compiler relies on basic building blocks to construct the layout of
different RAM/RF/Cache configurations. Check
[the compiler documentation](./docs/) for more info. The following shows how a
32x32 memory (DFF based) is constructed.

![](./docs/img/ram_ex.png)

The generated layouts by the DFFRAM compilers for RAM32 as well as its building
blocks are as follows:

* First, a byte, which is just 8 bits placed together...
  ![GDS layout of a byte](./docs/img/1x8.png)

* Put four of those side by side, and you get a 32-bit word...
  ![GDS layout of a word](./docs/img/1x32.png)

* Stack eight of those for an 8 word bank of RAM...
  ![GDS layout of 8 words stacked vertically](./docs/img/8x32.png)

* And stack 4 of these 8 words for a kilobit of RAM!
  ![GDS layout of 4x8 words stacked vertically](./docs/img/32x32.png)

* We can keep going, but these images aren't getting any smaller. As a bonus
  though, here is 64 kilobits: ![8kbytes](./docs/img/8kb_layout.png)

> That stuff you see on the right of each image? It's clock gates, decoders and
> the like. Don't worry about it.

## Available macro sizes

Release 2026.12.12 provides the following hardened SKY130 HD macros.
All 26 release jobs passed, including 14 RTL configurations, eight hardenings
and the package check. All 24 GDS streams match the ports and outline of
their configuration. The release notes give the OpenSTA readback procedure
for the packaged SDFs. [Download and release notes](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.12) ·
[Release CI](https://github.com/AUCOHL/DFFRAM/actions/runs/48968161513)

| Port configuration | Published sizes (words × bits) |
| --- | --- |
| 1RW RAM | 32 × 8, 32 × 16, 32 × 32, 128 × 32, 256 × 8, 256 × 16, 256 × 32 |
| 2R1W register file | 32 × 32 |

In `merged-artifacts.tgz`, each configuration has its own `SHA256SUMS`
under `artifacts/merged-artifacts/<words>x<bits>_<variant>/`. The 1 KiB
single-port LEF is `artifacts/merged-artifacts/256x32_DEFAULT/lef/RAM256.lef`.

For the experimental 512 B and 1 KiB 1RW1R hard macros with zero
antenna violations, DFFRAM #207 provides separate view bundles, siPath
manifests and routed-netlist verification. Slew, capacitance and fanout
violations remain open. [1RW1R views and signoff evidence](https://github.com/shalan/DFFRAM/blob/ef8e15abcc44b5109de6b35334cb7865f8322989/benchmarks/orram/receiver-diodes.md#downloading-the-verified-macro-views)

### Compiler limits and historical x32 views

The RAM compiler accepts the seven depths below with 8, 16, 24, 32, 40,
48, 56 or 64 bits per word. Each supports byte writes and either one
read/write port (1RW) or an additional independent read port (1RW1R).
The largest configurations are 2048 × 32 (8 KiB) for x32 and 2048 × 64
(16 KiB) overall. [RAM configuration](./models/ram/config.yml)

The #206 CI archive contains single-port 32 × 8, 32 × 16, 32 × 32,
128 × 32, 256 × 8, 256 × 16 and 256 × 32 macros, plus a 32 × 32
2R1W register file. The GDS, LEF, DEF, netlist and Liberty interfaces
were checked for all eight configurations. The two routed 1RW1R
benchmark macros are downloadable below. [Passing packaging run](https://github.com/AUCOHL/DFFRAM/actions/runs/48959808129) · [Upstream releases](https://github.com/AUCOHL/DFFRAM/releases)

| 32-bit RAM (words × bits) | Capacity | 1RW GDS with matching data pins and LEF outline (2025.11.10) | Routed 1RW1R netlist and Liberty in this benchmark |
| --- | ---: | :---: | :---: |
| 8 × 32 | 32 B | — | — |
| 32 × 32 | 128 B | KLayout and Magic | — |
| 128 × 32 | 512 B | Primary, KLayout and Magic | Yes |
| 256 × 32 | 1 KiB | KLayout and Magic | Yes |
| 512 × 32 | 2 KiB | — | — |
| 1024 × 32 | 4 KiB | — | — |
| 2048 × 32 | 8 KiB | — | — |

The GDS stream column records the historical 2025.11.10 release audit.
[Archived packaging measurements](./benchmarks/orram/README.md#prebuilt-release-views)

The benchmark publishes two banked 1RW1R gate netlists and nine
extracted Liberty corners per size.
[Routed gate netlists](./benchmarks/orram/verified-netlists) · [Liberty models](./benchmarks/orram/verified-timing)

> The 2025.11.10 1RW1R RTL had an undriven second read port at 32 words
> and above. Main includes the wiring fix from #194 through #206. Both ports passed
> functional simulation on the 128 × 32 and 256 × 32 SKY130 HD RTL and
> synthesized gate netlists. Both banked routed latch netlists passed the
> directed and workload tests with zero detailed-router violations. [Release issue](https://github.com/AUCOHL/DFFRAM/issues/198) ·
> [Dual-port routing, benchmarks and verification](./benchmarks/orram/1rw1r.md)

The [LibreLane flow](./librelane_plugin_dffram/flows.py) defines the placement,
routing, extraction and layout verification steps.

The optional siPath plugin builds and imports SKY130 HD 1RW and 1RW1R
hard macros. It can load the exact routed benchmark netlist and layout,
check both read buses and measure storage and die area before extraction
and signoff. [Plugin and commands](https://github.com/shalan/sipath/blob/main/plugins/dffram/README.md) ·
[siPath plugin PR](https://github.com/shalan/sipath/pull/216)

A full SKY130 HD run also writes per-corner Liberty timing models and SDF
under `products/<top>/lib/` and `products/<top>/sdf/`. The benchmark
includes downloadable Liberty models for both routed dual-port x32 macros.
[Macro timing views](./benchmarks/orram/1rw1r.md#macro-timing-views)

## File Structure

* `.github` contains files for GitHub actions.
* `docs/` contains documentation (😮)
* `rtl/` contains RTL RAM file generators for benchmarking and comparison
  purposes.
* `platforms/` contains PDK-specific files:
  * `<pdk-name>/`
    * `<scl-name>/`
      * `_building_blocks/` contains a hierarchy of building blocks supported by
        the compiler.
* [`placeram`](./librelane_plugin_dffram/scripts/odbpy/placeram/) is the custom
  placer Python module used by the flow.
* `scripts/` has assisting scripts used by the flow.
* `dffram.py` is the compilation flow going from building blocks to LVS.

# Comparisons

On single-port SKY130 HD macros the experimental byte-local placer with registered bank
select reaches 31,636 routed bits/mm² at 128 × 32 and 31,841 at
256 × 32 (1 KiB). Native ORRAM's best routed densities are 31,399 and
31,674 respectively. The comparison records routing, timing and physical
checks and separately reproduces the paper's 64-bit configurations.
[32-bit comparison](./benchmarks/orram/x32.md) · [Paper-size comparison](./benchmarks/orram/README.md)

The original banked 1RW1R macros reach 27,378 routed bits/mm² at 128 × 32
and 26,750 at 256 × 32. Both routed netlists passed the dual-port
regression and 512 checked workload cycles with zero detailed-router violations.
At 1 KiB, typical workload power is 7.012 mW versus 8.449 mW for the
registered ORRAM. Their typical setup-limited periods are 11.790 ns and
17.774 ns, respectively. Both embedded layouts passed Magic and KLayout DRC
and matched in Netgen LVS. Antenna and electrical violations keep signoff open.
[Dual-port benchmarks, verification and netlists](./benchmarks/orram/1rw1r.md)

Receiver-directed diode placement and short metal jumps cleared all SKY130 HD
antenna violations at both sizes. The worst measured ratios relative to the
applicable limit were 0.993325× at 128 × 32 and 0.963× at 256 × 32.
The repaired 1 KiB layout occupies 311,686 µm² and measured 11.519 ns and
6.829 mW at the typical corner. Both routed gate netlists passed the directed
and workload tests. Estimated power on the same workload was lower than
registered ORRAM in all nine extracted corners at both sizes. [Power by corner](./benchmarks/orram/receiver-power.csv)

Download the matching GDS, LEF, gate netlists, Liberty,
SDF and extracted parasitics for either macro. [512 B views](./benchmarks/orram/receiver-layouts/RAM128_1RW1R-views.tar.xz) · [1 KiB views](./benchmarks/orram/receiver-layouts/RAM256_1RW1R-views.tar.xz) · [PPA, verification and repair commands](./benchmarks/orram/receiver-diodes.md)

Smaller layouts meet a 2× project antenna ceiling while retaining nominal
flags. Their largest ratios are 1.907425× at 128 × 32 and 1.802700× at
256 × 32. Both pass extracted setup and hold at 16.5 ns in all nine corners.
[Area, period and power trade-offs](./benchmarks/orram/receiver-diodes.md#smaller-layouts-within-the-2-ceiling)

In SKY130 HD gate simulation at both depths, native ORRAM's automatic
latch selection at column mux 1 failed to retain data at an independent
read address. With a positive-transparent storage latch, mux 2 and mux 4
returned unknown read bits. Mux 1 passed with this latch. The routed PPA
table uses the passing mux-1 native and registered ORRAM configurations.
[ORRAM gate-level results and reproducer](./benchmarks/orram/1rw1r.md#orram-gate-level-verification)

The following historical comparison uses 32-bit words.

<table>
  <tr>
    <th rowspan="2">Size<sup>1</sup></th> 
    <th colspan="2">OpenRAM<sup>2</sup></th> 
    <th colspan="2">DFFRAM Compiler</th> 
    <th colspan="2">DFFRAM Netlist + OpenROAD Placer</th> 
    <th colspan="2">Memory RTL with OpenLane</th>
  </tr>
  <tr style="border-top:4px solid darkblue;">
    <td> Dim WxH (μm) </td> <td> Bit Density (bits/mm<sup>2</sup>) </td>
    <td> Dim WxH (μm) </td> <td> Bit Density (bits/mm<sup>2</sup>) </td>
    <td> Dim WxH (μm) </td> <td> Bit Density (bits/mm<sup>2</sup>) </td>
    <td> Dim WxH (μm) </td> <td> Bit Density (bits/mm<sup>2</sup>) </td>
  </tr>
  <tr>
    <td> 512 bytes </td>
    <td> N/A </td> <td> N/A </td>
    <td> 396.52 x 388.96 </td> <td> 26,557 </td>
    <td> 527.46 x 527.46 </td> <td> 14,722 </td>
    <td> 680.25 x 690.97 </td> <td> 8,714 </td>
  </tr>
  <tr>
    <td> 1 kbytes </td>
    <td> 386 x 456 </td> <td> 46,541 </td>
    <td> 792.58  x 397.12 <td> 26,027 </td>
    <td> 975.01 x 985.73 </td> <td> 8,523 </td>
    <td> 1,050 x 1,060 </td> <td> 7,360 </td>
  </tr>
  <tr>
    <td> 2 kbytes </td>
    <td> 659.98 x 398.18  </td> <td> 62,372 </td>
    <td> 792.58 x 786.08 </td> <td> 26,297 </td>
    <td> 1374.46 x 1385.18 </td> <td> 8,605 </td>
    <td> 1,439.615 x 1,450.335 </td> <td> 7,847 </td>
  </tr>
  <tr>
    <td> 4 kbytes </td>
    <td> 670.86 x 651.14 </td> <td> 75,014 </td>
    <td> 1,584.24 x 788.8 </td> <td> 26,196 </td>
    <td> 1940.45 x 1951.17 </td> <td> 8,654 </td>
    <td> 2,074 x 2,085 </td> <td> 7,578 </td>

</tr>
  <tr>
    <td> 8 kbytes </td>
    <td> N/A </td> <td> N/A </td>
    <td> 1,589 x 1,572</td> <td> 26,229 </td>
    <td> TBD </td> <td> TBD </td>
    <td> 2,686.610 x 2,697.330 </td> <td> 9,043 </td>
  </tr>
</table>

<sup>1</sup> All support 32-bit word reads and 1, 2, and 4 bytes
writes.\
<sup>2</sup> Values are based on the original layout produced by the
compiler. OpenRAM macros are typically wrapped to be useful w/ automated PnR
ASIC flows.

# ⚖️ Copyright and Licensing

<a id="copyright-and-licensing"></a>

Copyright ©2020-2023 The American University in Cairo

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
