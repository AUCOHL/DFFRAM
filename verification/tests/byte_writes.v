// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`ifndef DFFRAM_CELL_MODEL
`define DFFRAM_CELL_MODEL "sky130_fd_sc_hd.v"
`endif
`include `DFFRAM_CELL_MODEL

`ifndef DFFRAM_TEST_RAM
`define DFFRAM_TEST_RAM RAM32
`endif

module byte_writes #(parameter USE_LATCH = 1, parameter WORDS = 32, parameter MASK_PASSES = 1);
    localparam ADDR_BITS = $clog2(WORDS);
    localparam [31:0] DISABLED_READ = WORDS == 8 ? 32'bz : 32'b0;
    reg clk = 0;
    reg en = 1;
    reg [3:0] we = 0;
    reg [ADDR_BITS-1:0] addr = 0;
    reg [31:0] din = 0;
    wire [31:0] dout;
    reg [31:0] reference [0:WORDS-1];
    integer i, mask_round;

    always #50 clk = ~clk;
    `DFFRAM_TEST_RAM
`ifndef DFFRAM_GATE_LEVEL
    #(.WSIZE(4), .USE_LATCH(USE_LATCH))
`endif
    dut (
        .CLK(clk), .EN0(en), .WE0(we), .A0(addr), .Di0(din), .Do0(dout)
    );

    task write_word(input [ADDR_BITS-1:0] a, input [31:0] data, input [3:0] mask, input enable);
        integer b;
        begin
            @(posedge clk); #25;
            if (!en && dout !== DISABLED_READ)
                $fatal(1, "RAM%0d disabled read returned %h", WORDS, dout);
            addr = a; en = enable; din = data; we = mask;
            for (b = 0; b < 4; b = b+1)
                if (enable && mask[b])
                    reference[a][8*b +: 8] = data[8*b +: 8];
        end
    endtask

    initial begin
        if ($bits(dut.Di0) != 32 || $bits(dut.Do0) != 32 ||
            $bits(dut.WE0) != 4 || $bits(dut.A0) != ADDR_BITS)
            $fatal(1, "Expected a %0dx32 macro with four byte enables", WORDS);
        if (MASK_PASSES < 1) $fatal(1, "MASK_PASSES must be positive");
        for (i = 0; i < WORDS; i = i+1)
            write_word(i, 32'h51cd6427 ^ (i * 32'h30587291), 4'hf, 1);
        for (mask_round = 0; mask_round < MASK_PASSES; mask_round = mask_round+1) begin
            for (i = 0; i < WORDS; i = i+1) begin
                // Every enabled bit changes and every disabled write would corrupt the word.
                write_word(i, ~reference[i], i+mask_round, 1);
                write_word(i, ~reference[i], 4'hf, 0);
            end
            @(posedge clk); #25;
            if (dout !== DISABLED_READ) $fatal(1, "RAM%0d disabled read returned %h", WORDS, dout);
            en = 1; we = 0;
            for (i = 0; i < WORDS; i = i+1) begin
                addr = (17 * i) % WORDS;
                @(posedge clk); #25;
                if (dout !== reference[addr])
                    $fatal(1, "RAM%0d[%0d] mask pass %0d read %h, expected %h",
                           WORDS, addr, mask_round, dout, reference[addr]);
            end
        end
        $display("RAM%0dx32 byte writes passed (%0d masked writes and readbacks)", WORDS, WORDS*MASK_PASSES);
        $finish;
    end
endmodule
