# Using DFFRAM
DFFRAM is based around `placeram`, a Python module, and `dffram.py`, a Python
application.

`placeram` is a custom placer using OpenROAD's Python interface.
It places DFFRAM RAM/RF designs in a predetermined structure to avoid a lengthy
and inefficient manual placement process for RAM.

`dffram.py` runs the LibreLane flow that performs every step of hardening
the RAM modules from elaboration to GDS-II stream out. It incorporates `placeram`.

# Dependencies
* macOS or Linux
* The Nix Package Manager

## Installing Nix

Follow the guide at https://librelane.readthedocs.io/en/latest/getting_started/common/nix_installation/index.html

# Basic
```sh
git clone https://github.com/AUCOHL/DFFRAM 
cd DFFRAM
nix develop
./dffram.py 8x32 # <8-2048>x<8-64>
```

# Advanced
The compilation flow has four main arguments:
  * `--pdk`: The PDK
  * `--scl`: The Standard Cell Library
  * `--building-blocks`: The building blocks.
  * The Size (passed without a flag)

The compiler combines the generic hierarchy in `models/<building-blocks>/model.v` with `platforms/<pdk>/<scl>/block_definitions.v`. The model's `config.yml` lists the supported sizes and port configurations. [Supported PDKs and verification status](../Readme.md#platform-support-status)

For example:

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd -b ram 8x32
```

## Build from Python

With this checkout on `PYTHONPATH` in the LibreLane environment, import `build_ram` to batch builds. The function returns the final LibreLane state. Set `output_dir` to keep each build and its product views together.

```python
import os
from librelane_plugin_dffram.compiler import build_ram

for depth in (128, 256):
    state = build_ram(f"{depth}x32", variant="1RW1R",
                      pdk_root=os.environ["PDK_ROOT"], output_dir=f"macros/{depth}")
    print(depth, state.metrics.get("route__drc_errors"))
```

## Porting to another standard-cell library

1. Start with a PDK that LibreLane can harden. Confirm the PDK supplies technology and cell LEFs, Liberty timing, Verilog simulation models and GDS. Use the existing SKY130 HD and GF180MCU-D directories as worked examples. [Platform files](../platforms/)
2. Add `platforms/<pdk>/<scl>/block_definitions.v`. Map the modules instantiated by the shared RAM or register-file model to the library’s gates. Preserve the hierarchy and instance names that PlaceRAM matches, and check the polarity of selects, clock gates and tristate enables against the PDK models. [RAM hierarchy](../models/ram/model.v) · [PlaceRAM name patterns](../librelane_plugin_dffram/scripts/odbpy/placeram/rx.yml)
3. Add the library's `tech.yml` with the site dimensions, tap spacing, fill, decap and tap master patterns, routing layers and timing settings. The library must supply the fill widths used to close gaps between cells. [SKY130 HD configuration](../platforms/sky130A/sky130_fd_sc_hd/tech.yml) · [GF180 7-track configuration](../platforms/gf180mcuD/gf180mcu_fd_sc_mcu7t5v0/tech.yml)
4. Simulate the structural RAM against the PDK cells with `make -C verification rtl-x32 PDK=<pdk> SCL=<scl> PDK_ROOT=<absolute-path> WORDS=128`. Repeat with `VARIANT=1RW1R` and both values of `USE_LATCH`. Build the same shapes with `./dffram.py --manual-pdk --pdk-root <absolute-path> -p <pdk> -s <scl> 128x32` and add `-v 1RW1R` for the dual port. Inspect the flattened cell names and check that every instance was placed. Run the directed test against the final gate netlist, then check DRC, LVS, antenna and extracted timing. [GF180 port and validation commands](../benchmarks/gf180/README.md)

The RAM hierarchy uses byte-wide storage and byte write enables. A library port that decomposes a logical gate into several physical cells must account for every leaf in placement. The output-mux placer groups leaf cells by byte and bit.

## Options
For a 1RW or 1RW1R RAM, `--word-rows byte` puts one logical word on each
standard-cell row, keeps shared controls within their bank and places
byte-specific controls beside the corresponding data. The word decoders
sit near the word clock and select buffers at the right of the row. The
placer compares two orders for allocating controls and chooses the one
with the smaller peak control width. With
`--word-rows edge`, shared controls fill the shortest row at its right
edge. With `--word-rows paired`, two words share a row. The lower half
of the address range runs up the left side and the upper half runs down
the right side. This folds the byte layout into half as many rows and
changes the macro aspect ratio. All three layouts use the existing tap
spacing and macro halo.

For SKY130 HD 1RW, `--receiver-diode-map receivers.csv` places protection
diodes next to named bank inputs in the byte, paired or bit-column layout.
The map has `net,pin` columns and uses the flattened gate names. The placer
reuses a diode on the same net or adds an HD `diode_2` and connects its
signal and supplies. The 32-word example covers a reused address diode and
new diodes on two input buffers. [Example receiver map](../verification/tests/receiver_diodes_1rw.csv)

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd --word-rows byte --compact-read-drivers 128x32
```

This example builds a 512-byte latch RAM. Use `256x32` for 1 KiB. The
word-row layouts are experimental alternatives to the hierarchical
placer's `--pack-control-columns` and `--balance-mux-rows` options.

Use `--pack-control-columns` to place right-side RAM control cells across the
rows occupied by each bank. Use `--compact-read-drivers` to invert the write
data at each RAM32 bank and restore its polarity in smaller per-bit read
drivers. The read-driver option applies to 1RW and 1RW1R SKY130 HD RAMs with
at least 32 words. With `--balance-mux-rows`, the placer distributes each
output mux and its input diodes across their two rows and aligns each byte.
These three experimental options can be measured independently.
[Measured 32-bit footprints and verification results](../benchmarks/orram/x32.md)

### Simulating RAM without the standard-cell library

Compile `models/ram/behavioral.v` with the parent design for functional simulation. It exports the same RAM module names, parameters and ports for all compiler depths and byte widths, including the independent read port. The eight-word model has asynchronous reads and drives high impedance when disabled. The larger models register the read outputs and return zero for a disabled port. Latch writes follow data during the selected low phase. Flip-flop writes capture on the rising edge. `verification/check_behavioral.sh` compares both models directly across read/write collisions, masks, enables and clock phases.

### Connecting small SKY130 macros to a parent power grid

`./dffram.py --min-core-height 165 8x32` extends the row grid and its vertical met4 supply straps. Use the parent’s met5 pitch, offset and via enclosure to choose a core height. `--min-height` sets the outer die height by adding halo. A parent PDN test with a 153.6 µm met5 pitch and 38.4 µm stripe offset produced met4-to-met5 vias on both VPWR and VGND at macro y offsets of 20 µm and 100 µm. Reproduce the via counts by running `openroad -exit verification/check_parent_grid.tcl` with `PDK_ROOT`, `MACRO_LEF` pointing to the exported RAM8 LEF, and `MACRO_Y=20` or `100`.

### Physical fillers and array placement

Select specific installed filler or decap masters with a LibreLane override. PlaceRAM checks their row site, physical width and supply pins. The following substitution in a SKY130A 32 × 32 latch RAM placed 48 `fill_4`, 12 `fill_8` and 822 `decap_12` EF instances. Both the default and EF layouts passed detailed-routing DRC, Magic GDS DRC, LVS and 512 routed masked-write checks. KLayout measured LI1 drawing area (67/20, merged across the die) at 56.32% with the default cells and 45.75% with the EF cells. A whole-die fraction does not certify each PDK density window.

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd 32x32 \
  -c 'DFFRAM_PREFERRED_FILLERS=sky130_ef_sc_hd__fill_4 sky130_ef_sc_hd__fill_8 sky130_ef_sc_hd__decap_12'
```

For the 1024×16 SKY130 HD latch array, `--word-rows columns` placed all 16,384 read drivers at a single x coordinate per bit lane and row orientation. Alternate rows differed by one 0.46 µm site. [Original placement report](https://github.com/AUCOHL/DFFRAM/issues/144)

### Repairing slow-corner slew on an 8 × 32 single-port RAM

`./dffram.py -p sky130A -s sky130_fd_sc_hd --ram8-slew-repair 8x32` selects stronger tristate read drivers and the select and byte-write buffers that drive them. The option applies to a standalone SKY130 HD 8 × 32 1RW macro. The external load stays at 33.442 fF and the slew limit at 0.75 ns. The larger drivers increase latch macro area by 49.8%, so select this option when the default build misses the transition limit.

| SKY130A 8 × 32 build | Die area (µm²) | Slow-corner slew violations (min / nom / max RC) | Worst setup / hold slack at 16.5 ns (ns) | Detailed-route DRC | Post-route antenna |
| --- | ---: | --- | --- | ---: | --- |
| Default latch | 10,747.8 | 288 / 315 / 324 | +1.365 / +1.579 | 0 | 0 flagged pins |
| Repaired latch | 16,102.9 | 0 / 0 / 0 | +1.452 / +1.422 | 0 | 0 flagged pins |
| Repaired flip-flop (`--dff`) | 17,554.3 | 0 / 0 / 0 | +6.831 / +1.267 | 0 | 1 flagged pin, 1.859175× its limit |

Both repaired builds passed slew, maximum capacitance, maximum fanout, setup and hold across all nine extracted process/RC corners. On each routed gate netlist, the three address-bit checks and all 128 masked write/readbacks passed. The eight-word macro retains its asynchronous read and high-impedance disabled output. The antenna column uses an independent check on the detailed-routing database. [Reported slew issue](https://github.com/AUCOHL/DFFRAM/issues/196) · [Independent routing and antenna check](../benchmarks/orram/check_dual_route.tcl)

```sh
make -C verification rtl-x32 WORDS=8 RAM8_SLEW_REPAIR=1 PDK_ROOT="$PDK_ROOT"
make -C verification gate-level WORDS=8 PDK_ROOT="$PDK_ROOT" \
    GATE_NETLIST="$PWD/products/RAM8/nl/RAM8.nl.v"
```

### SKY130 HD 1RW1R read trees

For a 128 × 32 or 256 × 32 SKY130 HD 1RW1R latch RAM, use
`--local-dual-read`. Each eight-word slice has two independent read
trees. The compiler selects the placement, uses wirelength-based pins
and places receiver diodes. It uses the full global routing capacity
through met4, leaving met5 for the parent. After detailed routing, it
repairs the actual wires before extraction. This option works with the
standard four byte enables. Use the generated LEF for pin positions.

```sh
words=128  # or 256
./dffram.py --manual-pdk --pdk-root "$PDK_ROOT" -p sky130A -s sky130_fd_sc_hd \
    -v 1RW1R --latch --local-dual-read --run-tag local-read "${words}x32"
make -C verification rtl-x32 WORDS="$words" VARIANT=1RW1R LOCAL_DUAL_READ=1
make -C verification gate-level WORDS="$words" VARIANT=1RW1R LOCAL_DUAL_READ=1 \
    GATE_NETLIST="$PWD/products/RAM${words}_1RW1R/nl/RAM${words}_1RW1R.nl.v"
```

Set `PDK_ROOT` to the directory containing `sky130A` for the tests.
The full build runs `DFFRAM.RepairLocalRead` automatically. The step
reopens the detailed DEF, checks the PDK antenna rules and adds a short
jumper near the worst receiver of each failing net. On later passes it
splits long runs on the remaining nets. It also checks routing DRC on the
reopened layout and adjusts contacts on recognized stepped li1 pins.
For long read-pair detours, it can reroute part of a stronger output
connection to make room for the shorter read path. It rechecks every
changed route. Extracted timing must pass setup, hold, maximum slew,
capacitance and fanout checks at each configured corner.
The compiler stops if it cannot clear the violations. It preserves the
placed cells and gate netlist. Extraction and stream-out use the accepted
ODB and DEF. No archived patch or antenna waiver is needed.

Look under `runs/local-read/*-dffram-repairlocalread/pass-*` in the
design build directory for antenna and DRC reports. `jumps.csv` records
jumper coordinates and `detours.csv` records any read and output wire
changes. The product's `metrics.json` records the initial net and pin
counts, jumper and contact counts, `dffram__route__shortened_pairs`,
and the final `antenna__violating__nets`
and `antenna__violating__pins`. An optional `--antenna-feedback` audit
runs on the repaired database. Its threshold cannot relax the repair
step's nominal limit. Stopping at `OpenROAD.GeneratePDN` or
`OpenROAD.DetailedRouting` skips repair.

See [fresh compiler results](../benchmarks/orram/local-read/README.md#build-a-new-route-with-automatic-repairs).
Use the [signoff and PPA checks](../benchmarks/orram/local-read/README.md#check-a-finished-route)
to validate a new layout before using it in a parent. The
[downloadable macros](../benchmarks/orram/local-read/README.md#use-the-published-views)
are separate, previously verified routes with a siPath `macro.yaml`.
The Python equivalent of the circuit option is `build_ram("128x32",
variant="1RW1R", local_dual_read=True)`.
An explicit `--receiver-diode-map` replaces the automatic receiver list.

For other SKY130 HD 1RW1R experiments, `--banked-dual-read` enables 32-word read
banks, gated writes, compact read drivers and bit-column placement. Each
eight-word slice has a row for shared controls between its two groups
of four words. Use `BANKED_DUAL_READ=1` to select the same RTL in the
dual-port verification target.

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd -v 1RW1R --latch --banked-dual-read 128x32
make -C verification rtl-x32 WORDS=128 VARIANT=1RW1R BANKED_DUAL_READ=1 PDK_ROOT="$PDK_ROOT"
```

The earlier banked benchmark includes both routed netlists, nine-corner
extracted timing, workload power and physical checks. For a siPath
embedded child, use `sipath-dffram build` with `--variant 1RW1R
--banked-dual-read`. The plugin reserves met5 for the parent.
[Dual-port benchmarks](../benchmarks/orram/1rw1r.md) · [siPath plugin](https://github.com/shalan/sipath/pull/216)

Use `-c KEY=VALUE` to override a LibreLane flow setting. For example,
`-c DRT_THREADS=4` runs detailed routing with four threads. You can repeat
`-c` to set additional variables.

The earlier banked SKY130 HD 1RW1R layouts place the read outputs on the north edge, in increasing physical x order from `Do0[0]` through `Do0[31]`, then `Do1[0]` through `Do1[31]`. For a parent that needs a different order, copy the [RAM pin-order file](../models/ram/pin_order.cfg), list the desired pins or bus expressions under each edge, and build with `-c FP_PIN_ORDER_CFG=/absolute/path/to/pin_order.cfg`. An explicit sequence such as `Do0\[0\]`, `Do1\[0\]`, `Do0\[1\]`, `Do1\[1\]` on successive lines interleaves the two ports.

`--min-height <µm>` increases the die height and centers the existing core in the additional vertical halo. For a small macro in a parent power grid, check the macro's exported supply pin shapes against the parent strap pitch and offset. Increasing the halo alone does not extend the internal power grid.

For a full list of options, please invoke:
```sh
./dffram.py --help
```

### Pin placement and detailed-route antenna feedback

`--pin-placement wirelength` lets OpenROAD assign the macro ports to legal boundary tracks after PlaceRAM has placed the cells. Ports may change side and order. Use the generated LEF when integrating the macro. The `ordered` mode follows the model's `pin_order.cfg`. It is the default for the banked read path.

For SKY130 HD, `--antenna-feedback 2` checks the detailed wires and writes the bank-control inputs whose measured antenna ratio exceeds twice the foundry limit. Use two run tags to compare the original route with a new placement. This example builds a 128 × 32 RAM with a read/write port and an independent read port.

```sh
set -- -p sky130A -s sky130_fd_sc_hd -v 1RW1R --banked-dual-read \
  --pin-placement wirelength --antenna-feedback 2 -c DRT_THREADS=4
runs=build/sky130A-sky130_fd_sc_hd-latch/RAM128_1RW1R/runs
./dffram.py "$@" --run-tag baseline 128x32
./dffram.py "$@" --run-tag receivers --propose-jumpers \
  --receiver-diode-map "$runs"/baseline/*-dffram-antennafeedback/receivers.csv 128x32
```

For a single-port 1024 × 32, use `--word-rows byte --compact-read-drivers`, top `RAM1024` and size `1024x32` in both passes. The feedback map also supports paired or bit-column 1RW placement. Keep the size, variant and synthesis options consistent across passes. PlaceRAM checks each named input against its net, reuses a diode already connected to that net when available, and places the diode beside the receiver.

Each `*-dffram-antennafeedback` directory contains the OpenROAD `antenna.rpt`, the placeable inputs in `receivers.csv`, and flagged terminals outside the bank controls in `other-terminals.csv`. The native violation counts, counts above the chosen multiple, and highest failing multiple are in `or_metrics_out.json`. The ceiling is strict. A receiver at exactly 2× stays outside the feedback map and still contributes to the nominal foundry count.

`--propose-jumpers` also writes the audited `ram.def`, a trial layout in `jumpers/ram.def`, and the proposed via locations in `jumpers/jumps.csv`. The generator respects `RT_MAX_LAYER` (met4 by default on SKY130 HD). The normal flow continues with the original detailed route. Before using a trial layout, reopen it, check connectivity and routing DRC, compare the per-net and worst antenna ratios, and regenerate timing and physical views from the accepted wires. [Independent checks and per-net selection](../benchmarks/orram/receiver-diodes.md#using-a-prior-route-to-place-diodes) · [Compiler measurements](../benchmarks/1024x32/README.md#compiler-feedback-results)

### 64-bit SKY130 HD timing configurations

The default 32 × 64 1RW1R latch layout folds each word across four row groups and gives each eight-word read bus a local mux. The default 512 × 64 1RW layout uses bit columns. Its latch version delays the 64 write-data inputs for hold time. Its flip-flop version increases the drive of the 64 final read muxes. Explicit placement options continue to select their requested layout. Use `--no-ram32x64-slew-repair` or `--no-ram512-timing-repair` to reproduce the earlier defaults. [Build commands, gate tests and post-route timing](../benchmarks/sky130-x64/README.md)

### Secret Menu
DFFRAM supports a number of secret options you can use to further customize your experience. They are all passed as environment variables:

Variable Name|Effect
-|-
FORCE_ACCEPT_SIZE|DFFRAM checks that you are not using a size not officially marked supported as available by a certain building block set. If this environment variable is set to any value, the check is bypassed.
FORCE_DESIGN_NAME|Design names are found based on the size. If you'd like to force dffram to use a specific design name instead, set this environment variable to that name.


# Appendices
- [Appendix A: Using Opendbpy](./md/Using%20Opendbpy.md)
- [Appendix B: How PlaceRAM Works](./md/How%20PlaceRAM%20Works.md)
