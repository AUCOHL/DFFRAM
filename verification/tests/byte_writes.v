// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`include "sky130_fd_sc_hd.v"

`ifndef DFFRAM_TEST_RAM
`define DFFRAM_TEST_RAM RAM32
`endif

module byte_writes #(parameter USE_LATCH = 1, parameter WORDS = 32);
    localparam ADDR_BITS = $clog2(WORDS);
    reg clk = 0;
    reg en = 1;
    reg [3:0] we = 0;
    reg [ADDR_BITS-1:0] addr = 0;
    reg [31:0] din = 0;
    wire [31:0] dout;
    reg [31:0] reference [0:WORDS-1];
    integer i;

    always #50 clk = ~clk;
    `DFFRAM_TEST_RAM #(.WSIZE(4), .USE_LATCH(USE_LATCH)) dut (
        .CLK(clk), .EN0(en), .WE0(we), .A0(addr), .Di0(din), .Do0(dout)
    );

    task write_word(input [ADDR_BITS-1:0] a, input [31:0] data, input [3:0] mask, input enable);
        integer b;
        begin
            @(posedge clk); #10;
            addr = a; en = enable; din = data; we = mask;
            for (b = 0; b < 4; b = b+1)
                if (enable && mask[b])
                    reference[a][8*b +: 8] = data[8*b +: 8];
        end
    endtask

    initial begin
        for (i = 0; i < WORDS; i = i+1)
            write_word(i, 32'h51cd6427 ^ (i * 32'h30587291), 4'hf, 1);
        for (i = 0; i < WORDS; i = i+1) begin
            write_word(i, ~(32'h51cd6427 ^ (i * 32'h30587291)), i[3:0], 1);
            write_word(i, 0, 4'hf, 0);
        end
        @(posedge clk); #10;
        en = 1; we = 0;
        for (i = 0; i < WORDS; i = i+1) begin
            addr = (17 * i) % WORDS;
            @(posedge clk); #15;
            if (dout !== reference[addr])
                $fatal(1, "RAM%0d[%0d] read %h, expected %h", WORDS, addr, dout, reference[addr]);
        end
        $display("RAM%0dx32 byte writes passed", WORDS);
        $finish;
    end
endmodule
