// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`include "sky130_fd_sc_hd.v"

module read_interface #(parameter WORDS = 32, USE_LATCH = 1);
    reg clk = 0, en0 = 0, en1 = 0;
    reg [$clog2(WORDS)-1:0] a0 = 0, a1 = 0;
    reg [3:0] we = 0;
    reg [31:0] din = 0;
    wire [31:0] q0, q1;
    localparam FIRST = 32'h11223344, SECOND = 32'h55667788;

    always #50 clk = ~clk;

    `DFFRAM_TEST_RAM #(.WSIZE(4), .USE_LATCH(USE_LATCH)) dut (
        .CLK(clk), .EN0(en0), .A0(a0), .WE0(we), .Di0(din), .Do0(q0)
`ifdef DFFRAM_TEST_DUAL
        , .EN1(en1), .A1(a1), .Do1(q1)
`endif
    );

    task sample_edge;
        begin @(posedge clk); #15; end
    endtask

    task expect_reads(input [31:0] expected0, expected1);
        begin
            if (q0 !== expected0)
                $fatal(1, "Port 0: got %h, expected %h", q0, expected0);
`ifdef DFFRAM_TEST_DUAL
            if (q1 !== expected1)
                $fatal(1, "Port 1: got %h, expected %h", q1, expected1);
`endif
        end
    endtask

    initial begin
        sample_edge;
        en0 = 1; we = 4'hf; a0 = 3; din = FIRST; sample_edge;
        a0 = 7; din = SECOND; sample_edge;
        we = 0; a0 = 3; en1 = 1; a1 = 7; sample_edge;
        expect_reads(FIRST, SECOND);

        a0 = 7; a1 = 3; #20;
        if (WORDS == 8) expect_reads(SECOND, FIRST);
        else expect_reads(FIRST, SECOND);
        sample_edge;
        expect_reads(SECOND, FIRST);

        en0 = 0; en1 = 0; #20;
        if (WORDS == 8) expect_reads(32'bz, 32'bz);
        else expect_reads(SECOND, FIRST);
        sample_edge;
        if (WORDS == 8) expect_reads(32'bz, 32'bz);
        else expect_reads(0, 0);

        en0 = 1; en1 = 1; a0 = 3; a1 = 7; we = 1; din = 32'haa; sample_edge;
`ifdef DFFRAM_TEST_DUAL
        if (q1 !== SECOND) $fatal(1, "Independent read during write returned %h", q1);
`endif
        we = 0; a1 = 3; sample_edge;
        expect_reads(32'h112233aa, 32'h112233aa);
        $display("%m passed (WORDS=%0d, USE_LATCH=%0d)", WORDS, USE_LATCH);
        $finish;
    end
endmodule
