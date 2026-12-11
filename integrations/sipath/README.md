# DFFRAM plugin for siPath

This prototype builds a single-port SKY130 HD RAM from its word count and
width, or imports an existing routed run as a siPath child. DFFRAM owns
elaboration, structured placement and routing.
The plugin imports the exact run's OpenDB, gate netlist and SDC and registers
a `dffram_density` step through `sipath.plugins`. The step counts physical
storage cells, checks capacity against the top-level data pins and word count,
and measures the die area. siPath then runs extraction and its normal signoff.

## Run a child

Use a Python environment with siPath installed. The tested siPath revision is
`95ac1b8b747b42316575a00564494236d0620f4b`. Install the adapter from the
DFFRAM checkout. The compiler can run in its own LibreLane environment.
[siPath source](https://github.com/shalan/sipath/tree/95ac1b8b747b42316575a00564494236d0620f4b)

```sh
python -m pip install ./integrations/sipath
sipath plugins
sipath-dffram build 32x32 runs/ram32-compiler --dffram-root . --pdk-root "$PDK_ROOT" > child.yaml
sipath run child.yaml runs/dffram-child
```

The compiler job creates a new directory with its own build and products.
Pass `--compiler-python` to select a separate LibreLane Python environment.
The default is latch storage on SKY130A. The optional `--pack-control-columns`
and `--compact-read-drivers` select the same experiments as the compiler CLI.
To use an existing run, the equivalent import command is

```sh
sipath-dffram import build/sky130A-sky130_fd_sc_hd-latch/RAM32/runs/smoke32 > child.yaml
```

Pass the directory of a run that reached detailed routing. DFFRAM's shared
`products/RAM32` directory can be overwritten by other word widths and
storage modes. The generated design records absolute paths to this run and
maps the DFFRAM power and ground names into siPath. Keep the run directory
available while siPath uses it.

## Use a child in a parent

After qualifying the RTL interface and the routed child, use siPath's
`harden` command to publish its views. A parent instantiates the actual
Verilog master, then binds that instance to the exported directory.

```sh
sipath harden child.yaml views/ram32x32-latch
```

```yaml
macros:
  - inst: u_ram
    views: views/ram32x32-latch
```

siPath resolves child views when loading the parent design. This makes macro
generation and qualification a separate child job. Its RTL-generator interface
supplies Verilog to synthesis. The build command takes the shape and storage
type of a byte-masked 1RW child. Reusing qualified builds across parents
would require keys for source, PDK, settings and tool revisions. Distinct
shapes also need distinct Verilog/LEF/GDS master
names to coexist in one parent. The current compiler uses the same `RAM32`
master for multiple widths.
[siPath macro views contract](https://github.com/shalan/sipath/blob/95ac1b8b747b42316575a00564494236d0620f4b/docs/design-files.md) ·
[siPath plugin registry](https://github.com/shalan/sipath/blob/95ac1b8b747b42316575a00564494236d0620f4b/sipath/registry.py)

The SKY130A evaluation includes an exploratory parent built from a real
32 × 32 latch macro. It bound all nine Liberty process/RC corners, the LEF,
GDS and extracted SPICE, and placed the instance. The parent's
`allow_failed_signoff` setting was explicit because the child had outstanding
violations. The parent run ended at macro placement. Physical checks and the
registered-read test are recorded in the [comparison](../../benchmarks/orram/README.md).
