// SPDX-License-Identifier: Apache-2.0
// Functional read mode. Each output directly drives one top-level load.
module read_delay_256(
    input clk,
    input [7:0] addr_a, addr_b,
    output [31:0] dff_1rw, dff_1rw1r_a, dff_1rw1r_b,
    output [31:0] ihp_1p, ihp_2p_a, ihp_2p_b
);
    RAM256 d1(
        .CLK(clk), .EN0(1'b1), .WE0(4'b0), .A0(addr_a), .Di0(32'b0), .Do0(dff_1rw)
    );
    RAM256_1RW1R d2(
        .CLK(clk), .EN0(1'b1), .WE0(4'b0), .A0(addr_a), .Di0(32'b0), .Do0(dff_1rw1r_a),
        .EN1(1'b1), .A1(addr_b), .Do1(dff_1rw1r_b)
    );
    RM_IHPSG13_1P_256x32_c2_bm_bist s1(
        .A_CLK(clk), .A_MEN(1'b1), .A_REN(1'b1), .A_WEN(1'b0), .A_DLY(1'b1),
        .A_ADDR(addr_a), .A_DIN(32'b0), .A_BM(32'b0), .A_DOUT(ihp_1p),
        .A_BIST_EN(1'b0), .A_BIST_CLK(1'b0), .A_BIST_MEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_WEN(1'b0), .A_BIST_ADDR(8'b0), .A_BIST_DIN(32'b0), .A_BIST_BM(32'b0)
    );
    RM_IHPSG13_2P_256x32_c2_bm_bist s2(
        .A_CLK(clk), .A_MEN(1'b1), .A_REN(1'b1), .A_WEN(1'b0), .A_DLY(1'b1),
        .A_ADDR(addr_a), .A_DIN(32'b0), .A_BM(32'b0), .A_DOUT(ihp_2p_a),
        .A_BIST_EN(1'b0), .A_BIST_CLK(1'b0), .A_BIST_MEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_WEN(1'b0), .A_BIST_ADDR(8'b0), .A_BIST_DIN(32'b0), .A_BIST_BM(32'b0),
        .B_CLK(clk), .B_MEN(1'b1), .B_REN(1'b1), .B_WEN(1'b0), .B_DLY(1'b1),
        .B_ADDR(addr_b), .B_DIN(32'b0), .B_BM(32'b0), .B_DOUT(ihp_2p_b),
        .B_BIST_EN(1'b0), .B_BIST_CLK(1'b0), .B_BIST_MEN(1'b0), .B_BIST_REN(1'b0),
        .B_BIST_WEN(1'b0), .B_BIST_ADDR(8'b0), .B_BIST_DIN(32'b0), .B_BIST_BM(32'b0)
    );
endmodule
