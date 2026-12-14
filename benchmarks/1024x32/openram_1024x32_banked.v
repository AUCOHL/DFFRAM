// SPDX-License-Identifier: Apache-2.0
// Two 512x32 OpenRAM 1RW1R macros sharing a word-addressed 4 KiB interface.
module openram_1024x32_banked (
`ifdef USE_POWER_PINS
    inout vccd1, vssd1,
`endif
    input clk0, csb0, web0,
    input [3:0] wmask0,
    input [9:0] addr0,
    input [31:0] din0,
    output [31:0] dout0,
    input clk1, csb1,
    input [9:0] addr1,
    output [31:0] dout1
);
    reg bank0, bank1;
    wire [31:0] word0 [0:1];
    wire [31:0] word1 [0:1];

    always @(posedge clk0) bank0 <= addr0[9];
    always @(posedge clk1) bank1 <= addr1[9];
    assign dout0 = word0[bank0];
    assign dout1 = word1[bank1];

    genvar bank;
    for (bank = 0; bank < 2; bank = bank + 1) begin : banks
        localparam BANK_ID = (bank == 1);
        sky130_sram_2kbyte_1rw1r_32x512_8 ram (
`ifdef USE_POWER_PINS
            .vccd1(vccd1), .vssd1(vssd1),
`endif
            .clk0(clk0), .csb0(csb0 || addr0[9] != BANK_ID),
            .web0(web0), .wmask0(wmask0), .addr0(addr0[8:0]),
            .din0(din0), .dout0(word0[bank]),
            .clk1(clk1), .csb1(csb1 || addr1[9] != BANK_ID),
            .addr1(addr1[8:0]), .dout1(word1[bank])
        );
    end
endmodule
