// SPDX-License-Identifier: Apache-2.0
// Each port has two eight-word read buses. A byte-local selector chooses a bus
// and masks disabled reads before the output register samples it.
module RAM16_1RW1R #(parameter USE_LATCH=1, WSIZE=1) (
    input CLK,
    input [WSIZE-1:0] WE0,
    input EN0,
    input [3:0] A0,
    input [WSIZE*8-1:0] Di0,
    output [WSIZE*8-1:0] Do0,
    input EN1,
    input [3:0] A1,
    output [WSIZE*8-1:0] Do1
);
    wire CLK_buf, EN0_buf, EN1_buf;
    wire [WSIZE-1:0] WE0_buf, read_bank0, read_bank1, read_en0, read_en1;
    wire [3:0] A0_buf, A1_buf;
    wire [1:0] SEL0, SEL1;
    wire [WSIZE*8-1:0] local0 [0:1], local1 [0:1];
    wire [WSIZE*8-1:0] Do0_pre, Do1_pre;

`ifndef NO_DIODES
    (* keep = "true" *) DIODE DIODE_CLK (.DIODE(CLK));
    (* keep = "true" *) DIODE DIODE_A0 [3:0] (.DIODE(A0));
    DIODE DIODE_A1 [3:0] (.DIODE(A1));
`endif

    CLKBUF_4 CLKBUF (.X(CLK_buf), .A(CLK));
    CLKBUF_8 WEBUF[WSIZE-1:0] (.X(WE0_buf), .A(WE0));
    CLKBUF_8 A0BUF[3:0] (.X(A0_buf), .A(A0));
    CLKBUF_8 A1BUF[3:0] (.X(A1_buf), .A(A1));
    CLKBUF_8 EN0BUF (.X(EN0_buf), .A(EN0));
    CLKBUF_8 EN1BUF (.X(EN1_buf), .A(EN1));

    DEC1x2 DEC0 (.EN(EN0_buf), .A(A0_buf[3]), .SEL(SEL0));
    DEC1x2 DEC1 (.EN(EN1_buf), .A(A1_buf[3]), .SEL(SEL1));
    sky130_fd_sc_hd__buf_8 SELECT0BUF[WSIZE-1:0] (.A(A0_buf[3]), .X(read_bank0));
    sky130_fd_sc_hd__buf_8 SELECT1BUF[WSIZE-1:0] (.A(A1_buf[3]), .X(read_bank1));
    sky130_fd_sc_hd__buf_8 ENBYTE0[WSIZE-1:0] (.A(EN0_buf), .X(read_en0));
    sky130_fd_sc_hd__buf_8 ENBYTE1[WSIZE-1:0] (.A(EN1_buf), .X(read_en1));

    genvar i;
    for (i=0; i<2; i=i+1) begin : SLICE
        RAM8_1RW1R #(.USE_LATCH(USE_LATCH), .WSIZE(WSIZE)) RAM8 (
            .CLK(CLK_buf), .WE0(WE0_buf), .EN0(SEL0[i]), .EN1(SEL1[i]), .Di0(Di0),
            .Do0(local0[i]), .Do1(local1[i]), .A0(A0_buf[2:0]), .A1(A1_buf[2:0])
        );
    end
    for (i=0; i<WSIZE*8; i=i+1) begin : READBIT
        wire selected0, selected1;
        sky130_fd_sc_hd__mux2_4 RDMUX0 (.A0(local0[0][i]), .A1(local0[1][i]),
                                        .S(read_bank0[i/8]), .X(selected0));
        sky130_fd_sc_hd__mux2_4 RDMUX1 (.A0(local1[0][i]), .A1(local1[1][i]),
                                        .S(read_bank1[i/8]), .X(selected1));
        sky130_fd_sc_hd__and2_2 RDEN0 (.A(selected0), .B(read_en0[i/8]), .X(Do0_pre[i]));
        sky130_fd_sc_hd__and2_2 RDEN1 (.A(selected1), .B(read_en1[i/8]), .X(Do1_pre[i]));
    end

    OUTREG #(.WIDTH(WSIZE*8)) Do0_REG (.CLK(CLK_buf), .Di(Do0_pre), .Do(Do0));
    OUTREG #(.WIDTH(WSIZE*8)) Do1_REG (.CLK(CLK_buf), .Di(Do1_pre), .Do(Do1));
endmodule

module CLKBUF_8 (input A, output X);
    sky130_fd_sc_hd__clkbuf_8 __cell__ (.A(A), .X(X));
endmodule
