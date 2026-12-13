// SPDX-License-Identifier: Apache-2.0
// Four released SKY130 RAM256 hard macros and the parent bank-select logic.
module DFFRAM1024x32_1RW_banked (
`ifdef USE_POWER_PINS
    inout VPWR, VGND,
`endif
    input CLK, EN0,
    input [3:0] WE0,
    input [9:0] A0,
    input [31:0] Di0,
    output [31:0] Do0
);
    wire [31:0] bank_data [0:3];
    reg [1:0] read_bank;

    always @(posedge CLK) read_bank <= A0[9:8];
    assign Do0 = bank_data[read_bank];

    genvar bank;
    for (bank = 0; bank < 4; bank = bank + 1) begin : banks
        localparam [1:0] BANK_ID = bank;
        RAM256 ram (
`ifdef USE_POWER_PINS
            .VPWR(VPWR), .VGND(VGND),
`endif
            .CLK(CLK), .EN0(EN0 && A0[9:8] == BANK_ID),
            .WE0(WE0), .A0(A0[7:0]), .Di0(Di0), .Do0(bank_data[bank])
        );
    end
endmodule
