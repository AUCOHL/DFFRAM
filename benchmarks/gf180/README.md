# GF180MCU-D x32 memories

The GF180MCU-D DFFRAM implementation uses the `gf180mcu_fd_sc_mcu7t5v0` standard cells. The published SKY130 release contains **zero GF180 macros**. The foundry's GF180 SRAM library supplies physical IP for single-port memories. OpenRAM lists GF180 SRAM generation as unsupported and GF180 ROM generation as experimental. [DFFRAM release](https://github.com/AUCOHL/DFFRAM/releases/tag/2026.12.12r2) · [GF180 SRAM catalog](https://gf180mcu-pdk.readthedocs.io/en/latest/IPs/SRAM/gf180mcu_fd_ip_sram/index.html) · [OpenRAM platform support](https://github.com/VLSIDA/OpenRAM/blob/2f7b3866418ac1ce17ad959207a1489033d8c577/docs/source/basic_setup.md#gf180-setup)

### DFFRAM verification

On DFFRAM `1d90f82`, 128 × 32 and 256 × 32 failed functional simulation with the installed GF180 cell models. The single-port byte-write test read unknown data from word 17. The dual-port test read unknown data from a disabled port. Ken Pettit's `DEC3x8` fix connects the missing complement of address bit 2. That fix alone restored single-port reads and writes at both sizes. The dual-port byte also needed the active-high enable of each GF180 tristate buffer connected to the selected word. Each bit's local inverter now drives its own enable in both byte variants. [Ken Pettit's decoder patch](https://github.com/AUCOHL/DFFRAM/pull/205/commits/36cc253519c569c5ea066a0a3ff7ba09ee938014) · [GF180 implementation](../../platforms/gf180mcuD/gf180mcu_fd_sc_mcu7t5v0/block_definitions.v)

| Directed test on corrected design | 128 × 32 | 256 × 32 |
| --- | --- | --- |
| 1RW RTL, latches and flip-flops | Both pass, 2,048 masked writes and readbacks per mode | Both pass, 4,096 per mode |
| 1RW1R RTL, latches and flip-flops | Both pass, both ports and all 7 address bits | Both pass, both ports and all 8 address bits |
| 1RW1R latch, flattened Yosys netlist | Both ports pass | Both ports pass |

Use the open_pdks revision below with Icarus Verilog. These tests use the actual GF180 standard-cell models. The dual-port test checks independent enables, byte writes concurrent with reads, disabled outputs and the stability of sampled data across address changes. [Testbench](../../verification/tests/dual_port_reads.v) · [Byte-mask test](../../verification/tests/byte_writes.v)

```sh
export PDK_ROOT=/absolute/path/to/pdks
ciel enable --pdk-family gf180mcu --pdk-root "$PDK_ROOT" \
  -l gf180mcu_fd_pr -l gf180mcu_fd_sc_mcu7t5v0 -l gf180mcu_fd_ip_sram \
  8afc8346a57fe1ab7934ba5a6056ea8b43078e71
for n in 128 256; do
  for latch in 0 1; do
    for variant in DEFAULT 1RW1R; do
      make -C verification rtl-x32 PDK=gf180mcuD SCL=gf180mcu_fd_sc_mcu7t5v0 \
        WORDS="$n" USE_LATCH="$latch" VARIANT="$variant"
    done
  done
done
```

To simulate a flattened gate netlist, use the same `PDK`, `SCL`, `WORDS` and `VARIANT` with the `gate-level` target and set `GATE_NETLIST` to the absolute netlist path. The SKY130 banked read-driver layout and receiver-diode map are specific to SKY130 HD.

The siPath DFFRAM plugin currently accepts `sky130A` and `sky130B` with `sky130_fd_sc_hd`. The GF180 runs here use DFFRAM and LibreLane directly. [siPath plugin PDK checks](https://github.com/shalan/sipath/blob/1f2e9a6661042d12c65b5151de8be3912e91c038/plugins/dffram/sipath_dffram/import_run.py)

### Physical build

The GF180 latch hardening experiment uses the 1RW1R hierarchical placer, the platform's 16.5 ns clock, and LibreLane image `ghcr.io/librelane/librelane@sha256:009feda0c9c40236e138edf85acaa79270e500352d21c950203489ed9a8c205d`. The default allows Metal2 through Metal4 for signals and reserves 30% of routing resources. A second run from the same placed database enables Metal5 and sets the global router capacity adjustment to zero. These are per-run overrides.

Both five-metal layouts reached zero global overflow and zero detailed-routing DRC. Independent OpenROAD readback checked placement, confirmed that every signal net was routed and reported zero routing DRC at both sizes. The GDS files passed Magic DRC, and the Magic and KLayout streams had zero XOR differences. Netgen found a unique cell-level LVS match at both sizes with the GF180 library cells treated as black boxes. Both routed netlists passed the directed two-port test and the 512-cycle workload with 896 checked reads and 128 masked writes each.

| 1RW1R shape | Routed area (mm²) | Antenna-flagged nets / pins | Peak antenna / limit | Nets / pins above 2× | Extracted TT setup / hold slack (ns) | Timing corners passing at 16.5 ns | TT workload power (mW) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 32 | 1.123422 | 346 / 402 | 3.42915× | 137 / 173 | −2.309 / −0.791 | 3 / 9 | 245.181 |
| 256 × 32 | 2.315427 | 774 / 905 | 5.72445× | 330 / 407 | −12.785 / +0.886 | 0 / 9 | 481.351 |

TT is 5.0 V and 25 °C with nominal extracted RC. The worst 128-word receiver is a word's port-1 select buffer on Metal3 (1371.66 against a side-area limit of 400). At 256 words it is the first 128-word bank's write-enable buffer on `WE0[0]`, on Metal5 (2289.78 against 400). Both layouts exceed the 2× project ceiling and miss setup at TT. These are GF180 evaluation macros.

The power estimates use the 512-cycle zero-delay gate workload at 16.5 ns, with nominal SPEF and the GF180 5 V TT cell Liberty. OpenROAD annotated 71,674 and 143,657 pins from the VCD. Each shared-bus transition is attributed to its enabled GF180 tristate driver. Timing-dependent glitch power is excluded. The runs also record slew, capacitance and fanout violations. [Physical checks, power breakdowns and hashes](./routed.csv) · [All nine extracted timing corners](./timing.csv)

Both builds produced nine Liberty and SDF corners and three extracted SPEFs. OpenSTA 3.1.0 read the SDFs onto the routed netlists with the matching GF180 cell Liberty. In every corner all interconnect, setup and hold annotations matched. At 128 words it matched 5,132 of 16,420 pulse-width checks and 524 of 1,572 minimum-period checks. At 256 words it matched 10,266 of 32,846 and 1,050 of 3,150, respectively. Both fail the repository's complete timing-check annotation requirement. The slack in the table comes from extracted STA. [SDF readback check](../../verification/check_sdf.tcl)

```sh
words=128  # use 256 for the 1 KiB macro
build_ram() {
  ./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" \
    -p gf180mcuD -s gf180mcu_fd_sc_mcu7t5v0 --latch -v 1RW1R "$@" "${words}x32"
}
build_ram --to OpenROAD.GeneratePDN --run-tag gf180-place
run="$PWD/build/gf180mcuD-gf180mcu_fd_sc_mcu7t5v0-latch/RAM${words}_1RW1R/runs/gf180-place"
build_ram --from OpenROAD.GlobalRouting --with-initial-state "$run"/*-openroad-generatepdn/state_out.json \
  --run-tag gf180-metal5 -c RT_MAX_LAYER=Metal5 -c GRT_ADJUSTMENT=0
```

For an independent check, run the following with the saved detailed-routing database. The audit used OpenROAD from `ghcr.io/shalan/sipath-tools@sha256:e4642a8bc01181582a44b0fc7de4622b51e4811a8c7f80c2df59d1900422ea31`. The antenna tool exits with a failure status when a receiver exceeds the specified ceiling. [Route checker](../orram/check_dual_route.tcl) · [Antenna report reader](../orram/antenna_report.py)

```sh
repo="$PWD"
export ROUTED_ODB=/absolute/path/to/RAM128_1RW1R.odb
mkdir -p gf180-audit
(cd gf180-audit && openroad -threads 2 -no_init -exit \
  "$repo/benchmarks/orram/check_dual_route.tcl" > independent.log 2>&1)
python3 benchmarks/orram/antenna_report.py gf180-audit --max-multiple 2
```

Run the directed gate check, the workload scoreboard and the nominal power estimate against the generated views with the following command. It requires Icarus Verilog, Python 3 and OpenROAD. [Measurement script](./workload.sh)

```sh
sh benchmarks/gf180/workload.sh "$words" "products/RAM${words}_1RW1R" "gf180-results-$words"
```

### Foundry SRAM for a single x32 port

The PDK supplies synchronous 64, 128, 256 and 512-word ×8 SRAMs with bit-write masks. Four equal-depth instances share the clock, address and controls for each x32 bank. The 1024-word configuration uses two 512-word banks and samples the bank address on an enabled clock edge. The areas below sum the **child LEF footprints**. An enclosing parent adds bank logic, spacing, power distribution and signal routing. A simultaneous independent second read address requires a different implementation.

| Logical shape | Foundry instances | Size of each master (µm) | Sum of child areas (mm²) |
| --- | --- | --- | ---: |
| 128 × 32, 512 B | 4 × `gf180mcu_fd_ip_sram__sram128x8m8wm1` | 431.860 × 268.880 | 0.464474 |
| 256 × 32, 1 KiB | 4 × `gf180mcu_fd_ip_sram__sram256x8m8wm1` | 431.860 × 340.880 | 0.588850 |
| 1024 × 32, 4 KiB | 8 × `gf180mcu_fd_ip_sram__sram512x8m8wm1` | 431.860 × 484.880 | 1.675202 |

Each master has GDS, LEF, Verilog, Liberty, CDL and SPICE under `$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_ip_sram`. The synthesizable wrapper below gives a parent a single clock, active-high enable, four active-high byte write enables and 32 data bits. Set all byte write enables to zero for a read. Define `USE_POWER_PINS` for simulation with the foundry models and connect `VDD` and `VSS`. In a physical parent, place and supply each SRAM instance. [Wrapper RTL](./foundry_x32.v) · [Foundry SRAM documentation](https://gf180mcu-pdk.readthedocs.io/en/latest/IPs/SRAM/gf180mcu_fd_ip_sram/index.html)

```verilog
gf180_foundry_x32 #(.WORDS(256)) memory (
    .clk(clk), .en(en), .byte_we(we), .addr(addr),
    .din(write_data), .dout(read_data)
);
```

The wrapper passed all 16 byte masks and every address with the PDK models at all three depths. Yosys elaboration against the foundry Liberty produced four SRAM instances at 128 and 256 words and eight at 1024 words. [Scoreboard](../x32_mask_test.v)

```sh
for n in 128 256 1024; do
  make -C verification gf180-foundry-x32 WORDS="$n" PDK_ROOT="$PDK_ROOT"
done
```
