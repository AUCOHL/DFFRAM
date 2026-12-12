# SKY130 HD 1RW1R benchmarks

Updated 12 December 2026. Both macros have 32-bit words, four byte-write
enables, one read/write port and an independent read port. 128 words store
512 bytes and 256 words store 1 KiB. DFFRAM samples both read outputs on
the rising edge. The disabled port reads zero.

## Placement and verification

The byte-local placer keeps one logical word per physical row and places
the second port's enable buffers and tie cells beside their byte. The
compact circuit inverts data once per bit in each 32-word bank. Two small
inverting tristates restore its polarity on the two independent read buses.
Both options are experimental. [Placer](../../librelane_plugin_dffram/scripts/odbpy/placeram/word_rows.py)

| Macro | Hierarchical die, µm | Byte-local compact die, µm | Compact bits/mm² | Global overflow, hierarchical → compact | Compact RTL, latch / DFF | Compact post-global gates |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 128 × 32 | 608.58 × 530.40 | 477.48 × 353.60 | 24,260 | 757 → 0 | Pass / pass | Pass |
| 256 × 32 | 1,220.38 × 544.00 | 479.78 × 701.76 | 24,331 | 2,610 → 55 | Pass / pass | Pass |

These figures use the full macro outline at global routing, including the
halo. Both layouts use the same SKY130 HD library, latch storage and four
byte write enables. LibreLane 2.4.2 used met1–met5, global routing adjustment
zero and the corrected dual-read design from PR #194. The global-overflow
column sums overflow across the routing grid. At 128 words the first detailed
routing iteration reported 62,872 markers for the compact placement and
97,340 for the hierarchical placement. Final detailed-router counts and
extracted PPA are pending at this checkpoint.

The directed RTL regression writes and reads every address on both ports,
checks all four combinations of enables, applies all 16 byte masks during
peer reads, and changes each address bit between clock edges. Synthesized
and post-global latch gates passed both sizes on the hierarchical baseline.
The repository's earlier routed single-port checks are documented separately.
[Dual-port testbench](../../verification/tests/dual_port_reads.v) · [Single-port physical checks](./x32.md#physical-checks)

## ORRAM reference

The paper reports full-macro bit density for 64-bit words. It does not
publish timing or power for these dual-port configurations. We generated
a fresh ORRAM with OpenROAD `93e80ffb10`, one read/write port, one
dedicated read port, eight-bit masking and column mux 1.
[Paper, Table 1](https://arxiv.org/html/2607.12244v1#S4) · [Native generator](https://github.com/The-OpenROAD-Project/OpenROAD/tree/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram)

At 128 × 32 the automatic latch choice produced a 508.30 × 353.60 µm
macro with zero router violations. The gate simulation failed. On the
first masked write the other address should have returned `c11ad33b`;
both read ports returned the current input `f7358c98`. The generated
netlist drove the active-low `GATE_N` of `dlxtn_1` from the gated clock.
That clock stays low in unselected words, leaving their latches transparent.
The positive-transparent `dlxtp_1` passed the same simulation when substituted
in the gate netlist. The routed reference must explicitly select that
cell and pass functional verification before its PPA is published.
[Generator storage and clock wiring](https://github.com/The-OpenROAD-Project/OpenROAD/blob/93e80ffb10e39dc3ab0a8aca889c84f5a0ba8e3b/openroad/ram/src/ram.cpp#L151)

Native ORRAM reads combinationally and has no per-port enable. A second
reference adds physical output registers, enable gating and write masking
so both generators can be compared at the same read latency. The benchmark
workload initializes every word before measuring 512 cycles with both ports
enabled, 128 masked writes and 896 reads. Every measured read is checked
against a reference array. [Activity bench](./dual_port_activity.v) · [Common timing constraints](./dual_port.sdc)

## Reproduce the compact layout and RTL check

```sh
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
  --latch -v 1RW1R --word-rows byte --compact-read-drivers \
  -c RT_MAX_LAYER=met5 -c GRT_ADJUSTMENT=0 --to OpenROAD.GlobalRouting 128x32
make -C verification rtl-x32 VARIANT=1RW1R WORDS=128 USE_LATCH=1 \
  X32_RTL_FLAGS=-DDFFRAM_COMPACT_READ PDK_ROOT="$PDK_ROOT"
```

Use `256x32` and `WORDS=256` for 1 KiB, and `USE_LATCH=0` for flip-flop
RTL. To simulate a specific exported netlist use `make -C verification
gate-level` with `VARIANT=1RW1R`, `WORDS`, `PDK_ROOT` and the absolute
`GATE_NETLIST` path.
