# Native IHP SG13G2 RAM

DFFRAM maps its word decoders, byte write gates, storage, tristate read buses, output registers and multiplexers to `sg13g2_stdcell`. The macro has four byte enables at x32. The compiler supports a read/write port (1RW) and an optional independent read port (1RW1R). The IHP standard-cell LEF defines a 0.48 × 3.78 µm row site. The library supplies fill and decap cells and uses integrated taps. PlaceRAM reads the master widths from the LEF. Its post-route antenna repair uses metal jumpers to preserve the occupied rows. [IHP cell library](https://ihp-open-pdk.readthedocs.io/en/latest/libraries/sg13g2_stdcell/cells/index.html) · [LibreLane PDK configuration](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/librelane)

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

Use `-v 1RW1R` for the second port and `VARIANT=1RW1R` in verification. Use `--dff` to select flip-flops and `USE_LATCH=0` in RTL simulation. For dual-port gate simulation the top and netlist name are `RAM128_1RW1R`. The gate test also accepts the netlist written by the detailed-routing step.

## Verification status

RTL passed at 128 × 32 and 256 × 32 for both port counts and both storage types. The single-port test applies all sixteen byte masks to every address, then checks bank-select reads. The two-port test reads both ports concurrently and exercises same-address reads and masked writes. For zero-delay Icarus simulation the verification target connects the foundry timing checks' delayed ports to their inputs. The cell logic and UDP truth tables come from the pinned PDK. SDF-annotated simulation is a separate qualification step.

On the first 128 × 32 1RW latch layout, one mux input reached 528.59 / 200 = 2.643× the Metal2 cumulative antenna limit. Its diode was 60.48 µm away horizontally. The diode and mux arrays used different bit numbers within the byte. Giving them matching indices moved each diode beside its receiving bit. The next detailed route had **zero routing violations and zero antenna-violating pins** at the same 389,858 µm² die area, and passed its routed-netlist test.

## Post-layout results

These latch macros use ordered boundary pins, four routing threads and one jumper repair pass. Slack is the worst over three extracted nominal-RC corners at a 16.5 ns clock period (fast, typical and slow silicon). The antenna ratio is the maximum reported rule value divided by its own limit, including receivers that pass.

| Words × bits | Ports | Die area (µm²) | Setup (ns) | Hold (ns) | Detailed-route DRC | Antenna nets / pins over nominal | Nets above 2× | Peak ratio | Routed gate test |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 128 × 32 | 1RW | 389,858 | +2.457 | +1.757 | 0 | 0 / 0 | 0 | 0.885× | Pass |
| 128 × 32 | 1RW1R | 770,532 | +2.286 | +1.542 | 0 | 5 / 5 | 0 | 1.382× | Pass |
| 256 × 32 | 1RW | 789,504 | +2.023 | +1.600 | 0 | 4 / 8 | 0 | 1.315× | Pass |
| 256 × 32 | 1RW1R | 1,577,890 | +1.612 | +1.186 | 0 | 16 / 22 | 5 | 2.474× | Pass |

At 256 words (1 KiB), the address input to the output bank-select register was the worst antenna receiver in both macros. The compiler now instantiates an SG13G2 diode on the select input of each two-way output mux. PlaceRAM places it beside the select register. On the single-port macro this reduced the peak from 2.382× to 1.315×, and on the two-port macro from 4.238× to 2.474×. All four die areas stayed the same. The five remaining nets above 2× on the 256-word two-port macro are read address bit `A1[0]` and the four write enables `WE0[3:0]`. The worst is `WE0[3]` at the second bank's write-enable buffer on Metal5.

CI routes the 128- and 256-word single-port macros and runs their gate-level byte-write tests. For the 128-word macro it requires zero nominal antenna violations. For the 256-word macro it reopens the routed database, checks connectivity and routing DRC, and requires every antenna ratio to be at most 2× its PDK limit.

On the earlier bit-aligned layout, both 128 × 32 GDS layouts passed Magic DRC, stream-out XOR and Netgen LVS against the extracted cells. The independent IHP KLayout deck, including antenna and density, reported **23 markers on 11 metal-fill and density rules** for the standalone 128 × 32 1RW GDS. Sixteen were 800 × 800 µm coverage-window markers (four each on Metal2–Metal5). Seven were global density markers on Metal1–Metal5 and TopMetal1–TopMetal2. The IHP metal-fill scripts operate inside the chip edge seal. Check density and fill again in the assembled parent. [IHP DRC deck](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/klayout/tech/drc) · [Metal fill recipe](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/c4b8b4e5e7a05f375cca3815d51b3a37721fbf5c/ihp-sg13g2/libs.tech/klayout/tech/macros/sg13g2_filler_Metal.lym)

The siPath DFFRAM plugin currently accepts SKY130 HD. SG13G2 integration uses the compiler directly. Released hard-macro bundles currently target SKY130A.
