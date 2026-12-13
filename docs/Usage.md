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

The building block full set `pdk:scl:blocks` corresponds to `./platforms/<pdk>/<scl>/_building_blocks/<name>/model.v`. Building block sets are fundamentally similar with a number of exceptions, most importantly, the SCL used and supported sizes.

For example:

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd -b ram 8x32
```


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

For a SKY130 HD 1RW1R macro, `--banked-dual-read` enables 32-word read
banks, gated writes, compact read drivers and bit-column placement. Each
eight-word slice has a row for shared controls between its two groups
of four words. Use `BANKED_DUAL_READ=1` to select the same RTL in the
dual-port verification target.

```sh
./dffram.py -p sky130A -s sky130_fd_sc_hd -v 1RW1R --latch --banked-dual-read 128x32
make -C verification rtl-x32 WORDS=128 VARIANT=1RW1R BANKED_DUAL_READ=1 PDK_ROOT="$PDK_ROOT"
```

The dual-port benchmark includes both routed netlists, nine-corner
extracted timing, workload power and physical checks. For a siPath
embedded child, use `sipath-dffram build` with `--variant 1RW1R
--banked-dual-read`. The plugin reserves met5 for the parent.
[Dual-port benchmarks](../benchmarks/orram/1rw1r.md) · [siPath plugin](https://github.com/shalan/sipath/pull/216)

Use `-c KEY=VALUE` to override a LibreLane flow setting. For example,
`-c DRT_THREADS=4` runs detailed routing with four threads. You can repeat
`-c` to set additional variables.

For a full list of options, please invoke:
```sh
./dffram.py --help
```

### Secret Menu
DFFRAM supports a number of secret options you can use to further customize your experience. They are all passed as environment variables:

Variable Name|Effect
-|-
FORCE_ACCEPT_SIZE|DFFRAM checks that you are not using a size not officially marked supported as available by a certain building block set. If this environment variable is set to any value, the check is bypassed.
FORCE_DESIGN_NAME|Design names are found based on the size. If you'd like to force dffram to use a specific design name instead, set this environment variable to that name.


# Appendices
- [Appendix A: Using Opendbpy](./md/Using%20Opendbpy.md)
- [Appendix B: How PlaceRAM Works](./md/How%20PlaceRAM%20Works.md)
