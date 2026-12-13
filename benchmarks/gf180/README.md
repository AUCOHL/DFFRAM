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

### Physical build

The GF180 latch hardening experiment uses the 1RW1R hierarchical placer, the platform's 16.5 ns clock, and LibreLane image `ghcr.io/librelane/librelane@sha256:009feda0c9c40236e138edf85acaa79270e500352d21c950203489ed9a8c205d`. The default allows Metal2 through Metal4 for signals and reserves 30% of routing resources. A second run from the same placed database enables Metal5 and sets the global router capacity adjustment to zero. These are per-run overrides.

```sh
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" \
  -p gf180mcuD -s gf180mcu_fd_sc_mcu7t5v0 --latch -v 1RW1R \
  -c RT_MAX_LAYER=Metal5 -c GRT_ADJUSTMENT=0 128x32
```

### Foundry SRAM for a single x32 port

The PDK supplies synchronous 64, 128, 256 and 512-word ×8 SRAMs with bit-write masks. Four equal-depth instances share the clock, address and controls. Each supplies one byte of the 32-bit word. The following areas sum the **four bare LEF footprints**. An enclosing parent adds spacing, power distribution and signal routing. A simultaneous independent second read address requires a different implementation.

| Logical shape | Foundry master, four instances | Size of each master (µm) | Sum of four areas (mm²) |
| --- | --- | --- | ---: |
| 128 × 32, 512 B | `gf180mcu_fd_ip_sram__sram128x8m8wm1` | 431.860 × 268.880 | 0.464474 |
| 256 × 32, 1 KiB | `gf180mcu_fd_ip_sram__sram256x8m8wm1` | 431.860 × 340.880 | 0.588850 |

Each master has GDS, LEF, Verilog, Liberty, CDL and SPICE under `$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_ip_sram`. The check below instantiated the four PDK models at each depth, applied all 16 byte masks, and read every address back successfully. [Four-instance example and scoreboard](./foundry_x32_tb.v) · [Foundry SRAM documentation](https://gf180mcu-pdk.readthedocs.io/en/latest/IPs/SRAM/gf180mcu_fd_ip_sram/index.html)

```sh
ip="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_ip_sram"
for n in 128 256; do
  top="gf180mcu_fd_ip_sram__sram${n}x8m8wm1"
  iverilog -g2012 -Ttyp -s foundry_x32_tb "-Pfoundry_x32_tb.WORDS=$n" \
    "-DFOUNDRY_SRAM=$top" -o "/tmp/gf-foundry-$n.vvp" \
    benchmarks/gf180/foundry_x32_tb.v "$ip/verilog/$top.v"
  vvp "/tmp/gf-foundry-$n.vvp"
done
```
