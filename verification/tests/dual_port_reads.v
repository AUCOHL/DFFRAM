// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`ifndef DFFRAM_CELL_MODEL
`define DFFRAM_CELL_MODEL "sky130_fd_sc_hd.v"
`endif
`include `DFFRAM_CELL_MODEL

`ifndef DFFRAM_TEST_RAM
`define DFFRAM_TEST_RAM RAM32_1RW1R
`endif

module dual_port_reads #(parameter USE_LATCH = 1, parameter WORDS = 32);
    localparam ADDR_BITS = $clog2(WORDS);
    reg clk = 0;
    reg en0 = 0, en1 = 0;
    reg [ADDR_BITS-1:0] a0 = 0, a1 = 0;
    reg [3:0] we = 0;
    reg [31:0] din = 0;
    wire [31:0] do0, do1;
    reg [31:0] reference [0:WORDS-1];
    integer i, mask_index;

    always #50 clk = ~clk;
    `DFFRAM_TEST_RAM
`ifndef DFFRAM_GATE_LEVEL
    #(.WSIZE(4), .USE_LATCH(USE_LATCH))
`endif
    dut (.CLK(clk), .EN0(en0), .EN1(en1), .A0(a0), .A1(a1),
         .WE0(we), .Di0(din), .Do0(do0), .Do1(do1));

    task cycle(input [ADDR_BITS-1:0] rw_addr, ro_addr, input enable0, enable1,
               input [3:0] mask, input [31:0] data);
        integer b;
        reg [31:0] expected0, expected1;
        begin
            a0 = rw_addr; a1 = ro_addr; en0 = enable0; en1 = enable1;
            we = mask; din = data;
            expected0 = enable0 ? reference[rw_addr] : 0;
            expected1 = enable1 ? reference[ro_addr] : 0;
            @(posedge clk); #20;
            if ((!enable0 || mask == 0) && do0 !== expected0)
                $fatal(1, "Port 0 at %0d read %h, expected %h", rw_addr, do0, expected0);
            if (do1 !== expected1)
                $fatal(1, "Port 1 at %0d read %h, expected %h", ro_addr, do1, expected1);
            for (b = 0; b < 4; b = b+1)
                if (enable0 && mask[b]) reference[rw_addr][8*b +: 8] = data[8*b +: 8];
        end
    endtask

    initial begin
        if ($bits(dut.Di0) != 32 || $bits(dut.Do0) != 32 || $bits(dut.Do1) != 32 ||
            $bits(dut.WE0) != 4 || $bits(dut.A0) != ADDR_BITS || $bits(dut.A1) != ADDR_BITS)
            $fatal(1, "Expected a %0dx32 1RW1R macro with four byte enables", WORDS);
        @(posedge clk); #20;
        for (i = 0; i < WORDS; i = i+1)
            cycle(i, 0, 1, 0, 4'hf, 32'h51cd6427 ^ (i * 32'h30587291));
        for (i = 0; i < WORDS; i = i+1) begin
            cycle(i, ~i, 1, 1, 0, 0);
            // Read another word on port 1 while port 0 writes selected bytes.
            cycle(i, ~i, 1, 1, i[3:0], ~reference[i]);
            cycle(i, i, 0, 1, 4'hf, ~reference[i]);
            cycle(i, i, 1, 0, 0, 0);
            cycle(i, i, 0, 0, 0, 0);
        end
        if ($test$plusargs("all_masks")) begin
            // Toggle every selected byte. The other port reads a different
            // address during the write, then both ports check the new word.
            for (mask_index = 0; mask_index < 16; mask_index = mask_index+1)
                for (i = 0; i < WORDS; i = i+1) begin
                    cycle(i, ~i, 1, 1, mask_index[3:0], ~reference[i]);
                    cycle(i, i, 1, 1, 0, 0);
                end
            $display("Checked all 16 byte masks at %0d addresses", WORDS);
        end
        for (i = 0; i < ADDR_BITS; i = i+1) begin
            cycle(0, 0, 1, 0, 4'hf, 32'h12345678);
            cycle(1 << i, 0, 1, 1, 4'hf, 32'h87654321);
            cycle(0, 1 << i, 1, 1, 0, 0);
            a0 = 1 << i; a1 = 0; #20;
            if (do0 !== 32'h12345678 || do1 !== 32'h87654321)
                $fatal(1, "Address bit %0d changed a sampled output in the high phase", i);
            @(negedge clk); #20;
            if (do0 !== 32'h12345678 || do1 !== 32'h87654321)
                $fatal(1, "Address bit %0d changed a sampled output in the low phase", i);
            cycle(1 << i, 0, 1, 1, 0, 0);
        end
        $display("RAM%0dx32 1RW1R passed on both ports (%0d address bits)", WORDS, ADDR_BITS);
        $finish;
    end
endmodule
