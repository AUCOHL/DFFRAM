// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`include "sky130_fd_sc_hd.v"

`ifndef DFFRAM_TEST_RAM
`define DFFRAM_TEST_RAM RAM32
`endif

module read_bank_select #(parameter USE_LATCH = 1, parameter WORDS = 32);
    reg clk = 0;
    reg [3:0] we = 0;
    reg [$clog2(WORDS)-1:0] addr = 0;
    reg [31:0] din = 0;
    wire [31:0] dout;

    always #50 clk = ~clk;

    `DFFRAM_TEST_RAM #(.WSIZE(4), .USE_LATCH(USE_LATCH)) dut (
        .CLK(clk), .EN0(1'b1), .WE0(we), .A0(addr), .Di0(din), .Do0(dout)
    );

    initial begin
        // Set up each write before the low phase, including for latch storage.
        @(posedge clk); #10;
        addr = 0; din = 32'h12345678; we = 4'hf;
        @(posedge clk); #10;
        addr = WORDS/2; din = 32'h87654321;
        @(posedge clk); #10;
        addr = 0; we = 0;
        @(posedge clk); #20;
        if (dout !== 32'h12345678) $fatal(1, "First word read as %h", dout);

        // Change banks within the same clock cycle as the sampled read.
        addr = WORDS/2; #20;
        if (dout !== 32'h12345678) $fatal(1, "Read changed before the next edge to %h", dout);
        @(posedge clk); #20;
        if (dout !== 32'h87654321) $fatal(1, "Second word read as %h", dout);
        $display("Bank-select read passed");
        $finish;
    end
endmodule
