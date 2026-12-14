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
  --manual-pdk --pdk-root /work/pdks -p ihp-sg13g2 -s sg13g2_stdcell -c DRT_THREADS=4 128x32
make -C verification rtl-x32 PDK=ihp-sg13g2 SCL=sg13g2_stdcell PDK_ROOT="$PWD/pdks" WORDS=128
make -C verification gate-level PDK=ihp-sg13g2 SCL=sg13g2_stdcell PDK_ROOT="$PWD/pdks" \
  WORDS=128 GATE_NETLIST="$PWD/products/RAM128/nl/RAM128.nl.v"
```

Use `-v 1RW1R` for the second port and `VARIANT=1RW1R` in verification. Use `--dff` to select flip-flops and `USE_LATCH=0` in RTL simulation. For dual-port gate simulation the top and netlist name are `RAM128_1RW1R`. The gate test also accepts the netlist written by the detailed-routing step.

## Verification status

RTL passed at 128 × 32 and 256 × 32 for both port counts and both storage types. The single-port test applies all sixteen byte masks to every address, then checks bank-select reads. The two-port test reads both ports concurrently and exercises same-address reads and masked writes. For zero-delay Icarus simulation the verification target connects the foundry timing checks' delayed ports to their inputs. The cell logic and UDP truth tables come from the pinned PDK. SDF-annotated simulation is a separate qualification step.

The 128 × 32 1RW latch layout reached zero detailed-routing violations and passed all 2,048 masked-write/readback cases on the routed netlist. With a 16.5 ns clock, extracted worst setup slack was +2.410 ns and worst hold slack was +1.745 ns across the fast, typical and slow cell corners with nominal RC. One mux input exceeded the Metal2 cumulative antenna rule, 528.59 / 200 = **2.643×**. This exceeds the project's 2× exploratory threshold.

The siPath DFFRAM plugin currently accepts SKY130 HD. SG13G2 integration uses the compiler directly. Released hard-macro bundles currently target SKY130A.
