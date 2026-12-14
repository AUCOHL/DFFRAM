// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 The American University in Cairo Open Hardware Lab
`default_nettype none

module DEC1x2(input EN, A, output [1:0] SEL);
    wire a_n;
    sg13g2_inv_2 INV0 (.A(A), .Y(a_n));
    sg13g2_and2_2 AND0 (.A(EN), .B(a_n), .X(SEL[0]));
    sg13g2_and2_2 AND1 (.A(EN), .B(A), .X(SEL[1]));
endmodule

module DEC2x4(input EN, input [1:0] A, output [3:0] SEL);
    wire [1:0] a_n;
    sg13g2_inv_2 INV0 (.A(A[0]), .Y(a_n[0]));
    sg13g2_inv_2 INV1 (.A(A[1]), .Y(a_n[1]));
    sg13g2_and3_2 AND0 (.A(EN), .B(a_n[1]), .C(a_n[0]), .X(SEL[0]));
    sg13g2_and3_2 AND1 (.A(EN), .B(a_n[1]), .C(A[0]),   .X(SEL[1]));
    sg13g2_and3_2 AND2 (.A(EN), .B(A[1]),   .C(a_n[0]), .X(SEL[2]));
    sg13g2_and3_2 AND3 (.A(EN), .B(A[1]),   .C(A[0]),   .X(SEL[3]));
endmodule

module DEC3x8(input EN, input [2:0] A, output [7:0] SEL);
    wire [2:0] a, a_n;
    wire en;
    sg13g2_buf_2 ABUF[2:0] (.A(A), .X(a));
    sg13g2_buf_2 ENBUF (.A(EN), .X(en));
    sg13g2_inv_2 INV0 (.A(a[0]), .Y(a_n[0]));
    sg13g2_inv_2 INV1 (.A(a[1]), .Y(a_n[1]));
    sg13g2_inv_2 INV2 (.A(a[2]), .Y(a_n[2]));
    sg13g2_and4_2 AND0 (.A(en), .B(a_n[2]), .C(a_n[1]), .D(a_n[0]), .X(SEL[0]));
    sg13g2_and4_2 AND1 (.A(en), .B(a_n[2]), .C(a_n[1]), .D(a[0]),   .X(SEL[1]));
    sg13g2_and4_2 AND2 (.A(en), .B(a_n[2]), .C(a[1]),   .D(a_n[0]), .X(SEL[2]));
    sg13g2_and4_2 AND3 (.A(en), .B(a_n[2]), .C(a[1]),   .D(a[0]),   .X(SEL[3]));
    sg13g2_and4_2 AND4 (.A(en), .B(a[2]),   .C(a_n[1]), .D(a_n[0]), .X(SEL[4]));
    sg13g2_and4_2 AND5 (.A(en), .B(a[2]),   .C(a_n[1]), .D(a[0]),   .X(SEL[5]));
    sg13g2_and4_2 AND6 (.A(en), .B(a[2]),   .C(a[1]),   .D(a_n[0]), .X(SEL[6]));
    sg13g2_and4_2 AND7 (.A(en), .B(a[2]),   .C(a[1]),   .D(a[0]),   .X(SEL[7]));
endmodule

module MUX2x1 #(parameter WIDTH=32) (
    input CLK, input [WIDTH-1:0] A0, A1, input S, output [WIDTH-1:0] X
);
    localparam BYTES = WIDTH / 8;
    wire registered_s;
    wire reset_b;
    sg13g2_tiehi RESET_TIE (.L_HI(reset_b));
    wire [BYTES-1:0] sel;
`ifndef NO_DIODES
    // The bank address can cross the macro before reaching this select register.
    (* keep *) sg13g2_antennanp SEL_DIODE[0:0] (.A(S));
`endif
    sg13g2_dfrbpq_1 SELREG[0:0] (.CLK(CLK), .D(S), .RESET_B(reset_b), .Q(registered_s));
    sg13g2_buf_2 SEL0BUF[BYTES-1:0] (.A(registered_s), .X(sel));
    genvar i;
    for (i=0; i<BYTES; i=i+1) begin : M
`ifndef NO_DIODES
        // Use the same within-byte bit index as the protected mux input.
        (* keep *) sg13g2_antennanp DIODE_A0MUX[7:0] (.A(A0[8*i+:8]));
        (* keep *) sg13g2_antennanp DIODE_A1MUX[7:0] (.A(A1[8*i+:8]));
`endif
        sg13g2_mux2_1 MUX[7:0] (.A0(A0[8*i+:8]), .A1(A1[8*i+:8]), .S(sel[i]), .X(X[8*i+:8]));
    end
endmodule

module MUX4x1 #(parameter WIDTH=32) (
    input CLK, input [WIDTH-1:0] A0, A1, A2, A3, input [1:0] S, output [WIDTH-1:0] X
);
    localparam BYTES = WIDTH / 8;
    wire [1:0] registered_s;
    wire reset_b;
    sg13g2_tiehi RESET_TIE (.L_HI(reset_b));
    wire [BYTES-1:0] sel0, sel1;
`ifndef NO_DIODES
    (* keep *) sg13g2_antennanp SEL_DIODE[1:0] (.A(S));
`endif
    sg13g2_dfrbpq_1 SELREG[1:0] (.CLK(CLK), .D(S), .RESET_B(reset_b), .Q(registered_s));
    sg13g2_buf_2 SEL0BUF[BYTES-1:0] (.A(registered_s[0]), .X(sel0));
    sg13g2_buf_2 SEL1BUF[BYTES-1:0] (.A(registered_s[1]), .X(sel1));
    genvar i;
    for (i=0; i<BYTES; i=i+1) begin : M
`ifndef NO_DIODES
        // Use the same within-byte bit index as the protected mux input.
        (* keep *) sg13g2_antennanp DIODE_A0MUX[7:0] (.A(A0[8*i+:8]));
        (* keep *) sg13g2_antennanp DIODE_A1MUX[7:0] (.A(A1[8*i+:8]));
        (* keep *) sg13g2_antennanp DIODE_A2MUX[7:0] (.A(A2[8*i+:8]));
        (* keep *) sg13g2_antennanp DIODE_A3MUX[7:0] (.A(A3[8*i+:8]));
`endif
        sg13g2_mux4_1 MUX[7:0] (.A0(A0[8*i+:8]), .A1(A1[8*i+:8]),
            .A2(A2[8*i+:8]), .A3(A3[8*i+:8]), .S0(sel0[i]), .S1(sel1[i]), .X(X[8*i+:8]));
    end
endmodule

module OUTREG #(parameter WIDTH=32) (input CLK, input [WIDTH-1:0] Di, output [WIDTH-1:0] Do);
    localparam BYTES = WIDTH / 8;
    wire root_clk;
    wire [BYTES-1:0] byte_clk;
    sg13g2_buf_4 Root_CLKBUF (.A(CLK), .X(root_clk));
    sg13g2_buf_4 Do_CLKBUF[BYTES-1:0] (.A(root_clk), .X(byte_clk));
    genvar i;
    for (i=0; i<BYTES; i=i+1) begin : OUTREG_BYTE
        wire reset_b;
        sg13g2_tiehi RESET_TIE (.L_HI(reset_b));
`ifndef NO_DIODES
`ifdef DFFRAM_IHP_BANK_CONTROL_DIODES
        // The data pin is at the left edge of the 12.96 um register.
        (* keep *) sg13g2_antennanp DIODE_AT_D[7:0] (.A(Di[8*i+:8]));
`else
        (* keep *) sg13g2_antennanp DIODE[7:0] (.A(Di[8*i+:8]));
`endif
`endif
        sg13g2_dfrbpq_1 Do_FF[7:0] (.D(Di[8*i+:8]), .CLK(byte_clk[i]), .RESET_B(reset_b), .Q(Do[8*i+:8]));
    end
endmodule

// DFFRAM writes latches during the low phase and flip-flops on the rising edge.
module IHP_BYTE #(parameter USE_LATCH=1, DUAL=0) (
    input CLK, WE0, SEL0, SEL1, input [7:0] Di0, output [7:0] Do0, Do1
);
    wire write_enable, gated_clk, sel0_n, sel1_n, reset_b;
    wire [7:0] q;
`ifndef NO_DIODES
    (* keep *) sg13g2_antennanp DIODE_CLK (.A(CLK));
`endif
    sg13g2_and2_1 CGAND (.A(WE0), .B(SEL0), .X(write_enable));
    if (USE_LATCH) begin
        wire clk_n;
        sg13g2_inv_1 CLKINV (.A(CLK), .Y(clk_n));
        sg13g2_lgcp_1 CG (.CLK(clk_n), .GATE(write_enable), .GCLK(gated_clk));
    end else begin
        sg13g2_tiehi RESET_TIE (.L_HI(reset_b));
        sg13g2_lgcp_1 CG (.CLK(CLK), .GATE(write_enable), .GCLK(gated_clk));
    end
    sg13g2_inv_2 SEL0INV (.A(SEL0), .Y(sel0_n));
    if (DUAL) sg13g2_inv_2 SEL1INV (.A(SEL1), .Y(sel1_n));
    genvar i;
    for (i=0; i<8; i=i+1) begin : BIT
        if (USE_LATCH)
            sg13g2_dlhq_1 STORAGE (.GATE(gated_clk), .D(Di0[i]), .Q(q[i]));
        else
            sg13g2_dfrbpq_1 STORAGE (.CLK(gated_clk), .D(Di0[i]), .RESET_B(reset_b), .Q(q[i]));
        sg13g2_ebufn_2 OBUF0 (.A(q[i]), .TE_B(sel0_n), .Z(Do0[i]));
        if (DUAL) sg13g2_ebufn_2 OBUF1 (.A(q[i]), .TE_B(sel1_n), .Z(Do1[i]));
    end
endmodule

module WORD #(parameter USE_LATCH=1, WSIZE=1) (
    input CLK, SEL0, input [WSIZE-1:0] WE0, input [WSIZE*8-1:0] Di0, output [WSIZE*8-1:0] Do0
);
    wire clk_buf, sel0_buf;
    sg13g2_buf_4 CLKBUF (.A(CLK), .X(clk_buf));
    sg13g2_buf_2 SEL0BUF (.A(SEL0), .X(sel0_buf));
    genvar i;
    for (i=0; i<WSIZE; i=i+1) begin : BYTE
        IHP_BYTE #(.USE_LATCH(USE_LATCH)) B (.CLK(clk_buf), .WE0(WE0[i]),
            .SEL0(sel0_buf), .SEL1(1'b0), .Di0(Di0[8*i+:8]), .Do0(Do0[8*i+:8]), .Do1());
    end
endmodule

module WORD_1RW1R #(parameter USE_LATCH=1, WSIZE=1) (
    input CLK, SEL0, SEL1, input [WSIZE-1:0] WE0, input [WSIZE*8-1:0] Di0, output [WSIZE*8-1:0] Do0, Do1
);
    wire clk_buf, sel0_buf, sel1_buf;
    sg13g2_buf_4 CLKBUF (.A(CLK), .X(clk_buf));
    sg13g2_buf_2 SEL0BUF (.A(SEL0), .X(sel0_buf));
`ifdef DFFRAM_IHP_BANK_CONTROL_DIODES
    // The wider input gate lowers the antenna ratio on the decoded read wordline.
    sg13g2_buf_4 SEL1BUF (.A(SEL1), .X(sel1_buf));
`else
    sg13g2_buf_2 SEL1BUF (.A(SEL1), .X(sel1_buf));
`endif
    genvar i;
    for (i=0; i<WSIZE; i=i+1) begin : BYTE
        IHP_BYTE #(.USE_LATCH(USE_LATCH), .DUAL(1)) B (.CLK(clk_buf), .WE0(WE0[i]),
            .SEL0(sel0_buf), .SEL1(sel1_buf), .Di0(Di0[8*i+:8]), .Do0(Do0[8*i+:8]), .Do1(Do1[8*i+:8]));
    end
endmodule

module CLKBUF_2(input A, output X);
    sg13g2_buf_2 __cell__ (.A(A), .X(X));
endmodule
module CLKBUF_4(input A, output X);
    sg13g2_buf_4 __cell__ (.A(A), .X(X));
endmodule
module CLKBUF_16(input A, output X);
    sg13g2_buf_16 __cell__ (.A(A), .X(X));
endmodule
module EBUFN_2(input A, TE_B, output Z);
    sg13g2_ebufn_2 __cell__ (.A(A), .TE_B(TE_B), .Z(Z));
endmodule
module CONB(output HI, LO);
    assign HI = 1'b1;
    sg13g2_tielo __cell__ (.L_LO(LO));
endmodule
module DIODE(input DIODE);
    (* keep *) sg13g2_antennanp __cell__ (.A(DIODE));
endmodule
`default_nettype wire
