// SPDX-License-Identifier: Apache-2.0
// Cell-independent simulation model of the standard DFFRAM RAM interfaces.
`timescale 1ns/1ps
module DFFRAM_BEHAVIORAL #(parameter WORDS=32, WSIZE=1, USE_LATCH=1) (
    input CLK, EN0, EN1,
    input [WSIZE-1:0] WE0,
    input [$clog2(WORDS)-1:0] A0, A1,
    input [8*WSIZE-1:0] Di0,
    output [8*WSIZE-1:0] Do0, Do1
);
    reg [8*WSIZE-1:0] mem [0:WORDS-1];
    integer b;

    if (USE_LATCH) begin : latch_write
        // The byte clock gates track their decoded enables while CLK is high.
        // The selected storage latches then follow data throughout the low phase.
        reg [$clog2(WORDS)-1:0] write_addr;
        reg [WSIZE-1:0] write_mask;
        always @* if (CLK) begin
            write_addr = A0;
            write_mask = EN0 ? WE0 : {WSIZE{1'b0}};
        end
        always @* if (!CLK) begin
            for (b=0; b<WSIZE; b=b+1)
                if (write_mask[b]) mem[write_addr][8*b+:8] = Di0[8*b+:8];
        end
    end else begin : ff_write
        always @(posedge CLK) if (EN0) begin
            for (b=0; b<WSIZE; b=b+1)
                if (WE0[b]) mem[A0][8*b+:8] <= Di0[8*b+:8];
        end
    end

    if (WORDS == 8) begin : async_read
        assign Do0 = EN0 ? mem[A0] : {8*WSIZE{1'bz}};
        assign Do1 = EN1 ? mem[A1] : {8*WSIZE{1'bz}};
    end else begin : registered_read
        reg [8*WSIZE-1:0] q0, q1;
        always @(posedge CLK) begin
            q0 <= EN0 ? mem[A0] : {8*WSIZE{1'b0}};
            q1 <= EN1 ? mem[A1] : {8*WSIZE{1'b0}};
        end
        assign Do0 = q0;
        assign Do1 = q1;
    end
endmodule

`define DFFRAM_SIM_RAM(DEPTH) \
module RAM``DEPTH #(parameter USE_LATCH=1, WSIZE=1) ( \
    input CLK, input [WSIZE-1:0] WE0, input EN0, input [$clog2(DEPTH)-1:0] A0, \
    input [WSIZE*8-1:0] Di0, output [WSIZE*8-1:0] Do0); \
    DFFRAM_BEHAVIORAL #(.WORDS(DEPTH), .WSIZE(WSIZE), .USE_LATCH(USE_LATCH)) ram ( \
        .CLK(CLK), .EN0(EN0), .WE0(WE0), .A0(A0), .Di0(Di0), .Do0(Do0), \
        .EN1(1'b0), .A1({$clog2(DEPTH){1'b0}}), .Do1()); \
endmodule \
module RAM``DEPTH``_1RW1R #(parameter USE_LATCH=1, WSIZE=1) ( \
    input CLK, input [WSIZE-1:0] WE0, input EN0, input EN1, \
    input [$clog2(DEPTH)-1:0] A0, input [$clog2(DEPTH)-1:0] A1, \
    input [WSIZE*8-1:0] Di0, output [WSIZE*8-1:0] Do0, output [WSIZE*8-1:0] Do1); \
    DFFRAM_BEHAVIORAL #(.WORDS(DEPTH), .WSIZE(WSIZE), .USE_LATCH(USE_LATCH)) ram ( \
        .CLK(CLK), .EN0(EN0), .WE0(WE0), .A0(A0), .Di0(Di0), .Do0(Do0), \
        .EN1(EN1), .A1(A1), .Do1(Do1)); \
endmodule

`DFFRAM_SIM_RAM(8)
`DFFRAM_SIM_RAM(32)
`DFFRAM_SIM_RAM(128)
`DFFRAM_SIM_RAM(256)
`DFFRAM_SIM_RAM(512)
`DFFRAM_SIM_RAM(1024)
`DFFRAM_SIM_RAM(2048)
`undef DFFRAM_SIM_RAM
