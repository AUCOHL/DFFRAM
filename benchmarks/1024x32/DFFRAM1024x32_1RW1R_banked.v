// SPDX-License-Identifier: Apache-2.0
// Four SKY130 RAM256_1RW1R hard macros and the parent bank-select logic.
module DFFRAM1024x32_1RW1R_banked (
`ifdef USE_POWER_PINS
    inout VPWR, VGND,
`endif
    input CLK, EN0, EN1,
    input [3:0] WE0,
    input [9:0] A0, A1,
    input [31:0] Di0,
    output [31:0] Do0, Do1
);
    wire [31:0] bank_data0 [0:3];
    wire [31:0] bank_data1 [0:3];
    reg [1:0] read_bank0, read_bank1;

    // Select the bank sampled on the same edge as its registered read data.
    always @(posedge CLK) begin
        read_bank0 <= A0[9:8];
        read_bank1 <= A1[9:8];
    end
    assign Do0 = bank_data0[read_bank0];
    assign Do1 = bank_data1[read_bank1];

    genvar bank;
    for (bank = 0; bank < 4; bank = bank + 1) begin : banks
        localparam [1:0] BANK_ID = bank;
        RAM256_1RW1R ram (
`ifdef USE_POWER_PINS
            .VPWR(VPWR), .VGND(VGND),
`endif
            .CLK(CLK), .EN0(EN0 && A0[9:8] == BANK_ID),
            .EN1(EN1 && A1[9:8] == BANK_ID),
            .WE0(WE0), .A0(A0[7:0]), .A1(A1[7:0]),
            .Di0(Di0), .Do0(bank_data0[bank]), .Do1(bank_data1[bank])
        );
    end
endmodule
