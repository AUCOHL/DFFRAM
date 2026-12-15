# Native IHP SG13G2 RAM

DFFRAM maps its word decoders, byte write gates, storage, tristate read buses, output registers and multiplexers to `sg13g2_stdcell`. The macro has four byte enables at x32. The compiler supports a read/write port (1RW) and an optional independent read port (1RW1R). The IHP standard-cell LEF defines a 0.48 × 3.78 µm row site. The library supplies fill and decap cells and uses integrated taps. PlaceRAM reads the master widths from the LEF. Its post-route antenna repair uses metal jumpers to preserve the occupied rows. [IHP cell library](https://ihp-open-pdk.readthedocs.io/en/latest/libraries/sg13g2_stdcell/cells/index.html) · [LibreLane PDK configuration](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/librelane)

## Download a macro

The experimental SG13G2 release contains four latch-based hard macros. Each archive unpacks into its own directory and includes its siPath `macro.yaml`, GDS, LEF, DEF, OpenDB, gate and powered gate netlists, SDC, nominal SPEF, three Liberty and three SDF views, extracted SPICE and parent LVS CDL. Each bundle also carries a verification record, the standalone foundry DRC results and per-file SHA-256 checksums. [Versioned release and downloads](https://github.com/AUCOHL/DFFRAM/releases/tag/ihp-sg13g2-x32-v1)

| Words × bits | Capacity | 1RW | 1RW1R |
| --- | --- | --- | --- |
| 128 × 32 | 512 B | [RAM128](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-128x32-1rw.tar.gz) | [RAM128_1RW1R](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-128x32-1rw1r.tar.gz) |
| 256 × 32 | 1 KiB | [RAM256](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-256x32-1rw.tar.gz) | [RAM256_1RW1R](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-256x32-1rw1r.tar.gz) |

For example, download and verify the 1 KiB dual-port macro in the parent project.

```sh
bundle=ihp-sg13g2-256x32-1rw1r
mkdir -p views
gh release download ihp-sg13g2-x32-v1 --repo AUCOHL/DFFRAM \
    --pattern "$bundle.tar.gz" --pattern SHA256SUMS --dir views
(cd views && grep "  $bundle.tar.gz$" SHA256SUMS | sha256sum -c -)
tar -xzf "views/$bundle.tar.gz" -C views
(cd "views/$bundle" && sha256sum -c SHA256SUMS)
```

Set `PDK_ROOT` to the IHP-Open-PDK checkout at `c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c` used in the build instructions below. Select `pdk: ihp-sg13g2-dffram` in siPath. Instantiate the master listed in the table and bind the instance to the unpacked directory. Its vertical `VPWR` and `VGND` pins lie on TopMetal1. The four test parents used `grid_connects: [[TopMetal1, TopMetal2]]`. Each manifest records the outstanding signoff checks, so parent integration uses `allow_failed_signoff: true` on the instance. [siPath plugin and parent example](https://github.com/shalan/sipath/tree/main/plugins/dffram#ihp-sg13g2)

The archive digests are also recorded in the [source repository](./SHA256SUMS).

## Comparison with IHP SRAM

At 256 × 32 (1 KiB), the pinned IHP Open PDK ships two hard SRAMs, `RM_IHPSG13_1P_256x32_c2_bm_bist` and `RM_IHPSG13_2P_256x32_c2_bm_bist`. Both have bit-write masks and BIST. The two-port SRAM supports writes on either of two independent clocks. DFFRAM uses four byte-write enables, one clock and an optional second read-only port. The IHP catalog has no exact 128 × 32 master. [Foundry LEF catalog](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_sram/lef) · [Single-port specification](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_sram/doc/RM_IHPSG13_1P_256x32_c2_bm_bist.txt) · [Two-port specification](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_sram/doc/RM_IHPSG13_2P_256x32_c2_bm_bist.txt)

| 256 × 32 hard macro | LEF width × height (µm) | Footprint (mm²) | Stored bits/mm² | TT clock to data on port 0/A (ns) | TT clock to data on port 1/B (ns) |
| --- | --- | ---: | ---: | ---: | ---: |
| DFFRAM 1RW | 1,023.84 × 771.12 | 0.789504 | 10,376 | 2.3636 | — |
| IHP SRAM 1P | 416.64 × 118.78 | 0.049488 | 165,533 | 3.0764 | — |
| DFFRAM 1RW1R | 1,997.76 × 786.24 | 1.570719 | 5,215 | 2.6431 | 3.7538 |
| IHP SRAM 2P | 702.83 × 136.97 | 0.096267 | 85,097 | 3.0697 | 3.0697 |

Footprint is the complete placement area from `SIZE` in each delivered LEF. Density is 8,192 stored bits divided by that area. The 1P and 2P SRAMs are **15.95× and 16.32× denser** than the corresponding DFFRAMs. Both foundry GDS files have geometry extending 0.225 µm below the LEF boundary. [Released DFFRAM views](https://github.com/AUCOHL/DFFRAM/releases/tag/ihp-sg13g2-x32-v1) · [Foundry GDS](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_sram/gds)

The timing columns give the worst rising-clock-to-data delay over all 32 bits and either output transition on each read port. OpenSTA 3.1.0 read the distributed typical Liberty views at 1.20 V and 25 °C. The test connects each macro output directly to a 10 fF load, sets a 40 ps clock transition and uses functional read mode with BIST disabled. Both libraries use 50% delay thresholds. Their slew thresholds are 20–80% for DFFRAM and 30–70% for IHP SRAM. The DFFRAM output arcs depend on load alone. The foundry tables depend on clock slew and load. These read delays exclude input setup and internal cycle limits. A full-cycle frequency and matched workload power comparison remains open. The DFFRAM power estimates below use default activity on the extracted circuit. [Foundry Liberty](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.ref/sg13g2_sram/lib) · [Read-mode connections](./read_delay_256.v) · [Timing constraints](./read_delay_256.tcl)

To reproduce, unpack both 256 × 32 DFFRAM archives under `views/` and use the pinned PDK checkout from the build instructions. Run from the DFFRAM repository root.

```sh
git -C "$PDK_ROOT" sparse-checkout add ihp-sg13g2/libs.ref/sg13g2_sram
export IHP_SRAM="$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_sram"
export DFFRAM_VIEWS="$PWD/views"
sta -no_init -exit benchmarks/ihp/read_delay_256.tcl
```

## Build and verify

Use LibreLane 3.0.17 and its matching IHP PDK revision. Run these commands from the DFFRAM checkout. The project's SKY130/GF180 environment uses LibreLane 2.

```sh
git clone --filter=blob:none --no-checkout https://github.com/IHP-GmbH/IHP-Open-PDK.git pdks
git -C pdks sparse-checkout set ihp-sg13g2/libs.ref/sg13g2_stdcell ihp-sg13g2/libs.ref/sg13g2_io ihp-sg13g2/libs.tech
git -C pdks checkout c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c
image=ghcr.io/librelane/librelane@sha256:24640bd645ae992fa22d4a3e18fde10d728763c78fb140184f9975aa6c7d3e5e
docker run --rm -v "$PWD:/work" -w /work "$image" python3 dffram.py \
  --manual-pdk --pdk-root /work/pdks -p ihp-sg13g2 -s sg13g2_stdcell -c DRT_THREADS=4 -c DRT_ANTENNA_REPAIR_ITERS=1 128x32
make -C verification rtl-x32 PDK=ihp-sg13g2 SCL=sg13g2_stdcell PDK_ROOT="$PWD/pdks" WORDS=128
make -C verification gate-level PDK=ihp-sg13g2 SCL=sg13g2_stdcell PDK_ROOT="$PWD/pdks" \
  WORDS=128 GATE_NETLIST="$PWD/products/RAM128/nl/RAM128.nl.v"
```

Use `-v 1RW1R` for the second port and `VARIANT=1RW1R` in verification. Use `--dff` to select flip-flops and `USE_LATCH=0` in RTL simulation. For dual-port gate simulation the top and netlist name are `RAM128_1RW1R`. The gate test also accepts the netlist written by the detailed-routing step. A full build writes GDS, LEF, a gate netlist, SDF, SPEF and Liberty timing views under `products/<top>/`. The Liberty subdirectories are `nom_fast_1p32V_m40C`, `nom_typ_1p20V_25C` and `nom_slow_1p08V_125C`.

## Verification status

RTL passed at 128 × 32 and 256 × 32 for both port counts and both storage types. The single-port test applies all sixteen byte masks to every address, then checks bank-select reads. The two-port test reads both ports concurrently and exercises same-address reads and masked writes. For zero-delay Icarus simulation the verification target connects the foundry timing checks' delayed ports to their inputs. The cell logic and UDP truth tables come from the pinned PDK. SDF-annotated simulation is a separate qualification step.

On the first 128 × 32 1RW latch layout, one mux input reached 528.59 / 200 = 2.643× the Metal2 cumulative antenna limit. Its diode was 60.48 µm away horizontally. The diode and mux arrays used different bit numbers within the byte. Giving them matching indices moved each diode beside its receiving bit. The next detailed route had **zero routing violations and zero antenna-violating pins** at the same 389,858 µm² die area, and passed its routed-netlist test.

## Post-layout results

These latch macros use ordered boundary pins, four routing threads and one jumper repair pass. Die area uses the released LEF outline. Slack is the worst over three extracted nominal-RC corners at a 16.5 ns clock period (fast, typical and slow silicon). The OpenROAD antenna ratio is the maximum reported rule value divided by its own limit, including receivers that pass. To inspect it, open `products/<top>/odb/<top>.odb` with OpenROAD’s `read_db`, then run `check_antennas -verbose -report_file antenna-full.rpt`.

OpenSTA estimates power at typical silicon, 1.20 V and 25 °C using extracted parasitics and default switching activity. The power estimate includes internal, switching and leakage power.

| Words × bits | Ports | Die area (µm²) | Worst setup (ns) | Worst hold (ns) | Estimated TT power (mW) |
| --- | --- | ---: | ---: | ---: | ---: |
| 128 × 32 | 1RW | 389,858 | +2.457 | +1.757 | 3.941 |
| 128 × 32 | 1RW1R | 770,532 | +2.286 | +1.542 | 5.733 |
| 256 × 32 | 1RW | 789,504 | +2.023 | +1.600 | 7.881 |
| 256 × 32 | 1RW1R | 1,570,719 | +1.923 | +1.113 | 11.417 |

| Words × bits | Ports | Detailed-route DRC | Antenna nets / pins over nominal | Nets above 2× | Peak ratio | Routed gate test |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 128 × 32 | 1RW | 0 | 0 / 0 | 0 | 0.885× | Pass |
| 128 × 32 | 1RW1R | 0 | 5 / 5 | 0 | 1.382× | Pass |
| 256 × 32 | 1RW | 0 | 4 / 8 | 0 | 1.315× | Pass |
| 256 × 32 | 1RW1R | 0 | 7 / 8 | 0 | 1.523× | Pass |

At 256 words (1 KiB), the original peak was 2.382× for 1RW and 4.238× for 1RW1R. A diode beside each two-way output mux's select register brought those peaks to 1.315× and 2.474×. For the 1RW1R latch layout, four write enables and one read-address bit still exceeded 2×. The compiler now places eight new write-enable diodes and the existing address diodes beside their bank buffers, uses a larger second-port word-select buffer, and places each output-register diode on the side containing its D pin. The register is 12.96 µm wide and its D pin begins 0.255 µm from the left edge. The resulting 1 KiB two-port layout uses 7,170 µm² less area than the original. Its peak is 304.59 / 200 = **1.52295×** at an internal read-select receiver on Metal4.

CI builds all four latch macros, simulates their routed netlists and independently reopens each routed database to check connectivity, routing DRC and the 2× antenna ceiling. The 128 × 32 1RW regression also requires zero nominal antenna violations. The RTL matrix exercises both storage types and both port configurations.

All four initial bit-aligned GDS layouts passed Magic DRC, stream-out XOR and Netgen LVS. The independent IHP KLayout deck, including antenna and density, reported **23 markers on 11 metal-fill and density rules** on the 128 × 32 1RW standalone GDS both before and after the select-diode change. Sixteen are 800 × 800 µm coverage-window markers (four each on Metal2–Metal5). Seven are global density markers on Metal1–Metal5 and TopMetal1–TopMetal2. The IHP metal-fill scripts operate inside the chip edge seal. Check density and fill again in the assembled parent. [Initial GDS verification](https://github.com/AUCOHL/DFFRAM/pull/214) · [Updated layout verification](https://github.com/AUCOHL/DFFRAM/pull/217) · [IHP DRC deck](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/klayout/tech/drc) · [Metal fill recipe](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/klayout/tech/macros/sg13g2_filler_Metal.lym)

The foundry's full standalone KLayout deck was also run on each **distributed GDS**, with antenna and density enabled and recommended rules excluded. The downloadable archives include each marker database as `verification/foundry-drc.lyrdb`.

| Layout | Total KLayout markers | Fill and density | Antenna |
| --- | ---: | ---: | ---: |
| 128 × 32 1RW | 23 | 23 | 0 |
| 128 × 32 1RW1R | 35 | 35 | 0 |
| 256 × 32 1RW | 87 | 31 | 56 |
| 256 × 32 1RW1R | 53 | 53 | 0 |

The 56 antenna markers in the 1 KiB single-port GDS span five cumulative `Ant.b` layer checks. The largest measured ratio was 266.942 against a limit of 200, or **1.335×**. KLayout reports shapes at fabrication layers, while OpenROAD reports receiving pins on nets. The full GDS deck and the independently reopened routing database each reported zero antenna ratios above 2×. Standalone fill and density findings remain on all four macros.

## siPath integration checks

siPath imported the four released layouts and counted their physical storage cells. The timing below is the worst slack over the three siPath process corners at 16.5 ns, using siPath's own extraction. Its electrical checks and nominal antenna results are recorded in the manifests.

| Layout | Storage bits | Setup (ns) | Hold (ns) | Slew / capacitance / fanout violations |
| --- | ---: | ---: | ---: | ---: |
| 128 × 32 1RW | 4,096 | +2.449 | +1.767 | 0 / 0 / 129 |
| 128 × 32 1RW1R | 4,096 | +2.287 | +1.535 | 0 / 0 / 129 |
| 256 × 32 1RW | 8,192 | +2.009 | +1.620 | 0 / 0 / 258 |
| 256 × 32 1RW1R | 8,192 | +1.877 | +1.156 | 4 / 16 / 258 |

For each macro, a separate RTL parent completed synthesis, floorplanning, placement and power-grid generation. OpenROAD connected both macro supply pins with zero special-net shorts. A second set of RTL parents with registered macro outputs reached detailed routing with zero violations and zero unrouted nets in all four cases. A fresh 128 × 32 1RW build through the plugin reproduced the released DEF and gate netlist byte for byte. OpenSTA read every released SDF against its matching gate netlist and foundry Liberty. All interconnect arcs and timing checks annotated at all three corners. Cell-delay annotation is partial. The per-corner counts are in each archive. [Plugin integration](https://github.com/shalan/sipath/pull/248) · [Producer CI on the released source](https://github.com/AUCOHL/DFFRAM/actions/runs/49400838461)

Independent Magic extraction from the four published macro GDS files and four routed parent GDS files also passed transistor-level Netgen LVS against the delivered CDL and foundry device netlists. All eight comparisons matched with zero unmatched devices or nets and zero reported property discrepancies. A separate KLayout device-LVS run on each parent reached its two-hour limit without a verdict. A rebuild at the release tag passed all four native routing and simulation jobs. [Device-level LVS reports and reproduction](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-x32-v1-device-lvs.zip) · [Routed parent RTL, YAML and cell-level LVS](https://github.com/AUCOHL/DFFRAM/releases/download/ihp-sg13g2-x32-v1/ihp-sg13g2-x32-v1-parent-checks.zip) · [Release-tag CI](https://github.com/AUCOHL/DFFRAM/actions/runs/49485881740)
