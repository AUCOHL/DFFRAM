# Macro interfaces

## RAM ports

The 1RW RAM uses port 0. The 1RW1R RAM adds an independently enabled read port on the same clock. The names below match the Verilog macros. For a 32-bit word, `WSIZE` is 4.

| Signal | Direction | Width | Function |
| --- | --- | --- | --- |
| `CLK` | Input | 1 | Common clock |
| `EN0`, `A0` | Input | 1, log₂(words) | Enable and word address for port 0 |
| `WE0` | Input | WSIZE | Active-high byte write enables. Bit 0 selects `Di0[7:0]`. |
| `Di0`, `Do0` | Input, output | 8 × WSIZE each | Port 0 write data and read data |
| `EN1`, `A1` | Input | 1, log₂(words) | Enable and word address for the extra read port on 1RW1R |
| `Do1` | Output | 8 × WSIZE | Port 1 read data on 1RW1R |

### Registered reads at 32 words and above

For the supported depths from 32 to 2048 words, each enabled read port samples its addressed word on the rising edge. Its output holds that sample until the next rising edge. A disabled port samples zero. An enabled write updates only the selected bytes. A simultaneous read on the other port at a different address returns that word normally. Code that must work across storage modes should sample a written address on a later read edge. The verified interface does not specify old or new data on a same-address read during a write.

For example, suppose word 3 contains `0x11223344` and word 7 contains `0x55667788`. Inputs in each row are stable before the rising edge.

| Edge | Port 0 operation | Port 1 operation | `Do0` after edge | `Do1` after edge |
| --- | --- | --- | --- | --- |
| 1 | Read word 3 | Disabled | `0x11223344` | `0` |
| 2 | Write `0xAA` to byte 0 of word 3 | Read word 7 | Unspecified during write | `0x55667788` |
| 3 | Disabled | Read word 3 | `0` | `0x112233AA` |

### Eight-word RAMs

`RAM8` and `RAM8_1RW1R` expose the output of the selected word directly. Address and enable changes affect read data after propagation, even between clock edges. A disabled port is high impedance (`Z`). During a write an enabled port continues to expose the selected word. With latch storage, data can propagate while the gated write latch is transparent. A parent that needs a registered output must sample the read data itself or use a larger registered macro. [RAM hierarchy](../../models/ram/model.v)

## Register File (2R1W) Interface
| Port  | Direction  | Size  | Function |
| ------------ | ------------ | ------------ |------------ |
| CLK | input  | 1  | Clock (positive edge triggered) |
| WE | input  |  1 | Write enable  |
| RA  | input  | 5  | Register number for read port A |
| RB  | input  | 5  | Register number for read port B |
| RW  | input  | 5  | Register number for write port W |
| DA  | output  | 32  | Data out (port A)|
| DB  | output  | 32  | Data out (port B)|
| DW  | input  | 32  | Data in (port W)|

![Memory waveform](../img/rf_2r1w_ifc.png)	

[WaveDrom source for the register-file diagram](../img/ifc.json)
