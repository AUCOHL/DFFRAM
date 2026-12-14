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

module read_bank_select #(parameter USE_LATCH = 1, parameter WORDS = 32);
    localparam [31:0] BEFORE_NEXT_EDGE = WORDS == 8 ? 32'h87654321 : 32'h12345678;
    reg clk = 0;
    reg [3:0] we = 0;
    reg [$clog2(WORDS)-1:0] addr = 0;
    reg [31:0] din = 0;
    wire [31:0] dout;
    integer addr_bit;

    always #50 clk = ~clk;

    `DFFRAM_TEST_RAM
`ifndef DFFRAM_GATE_LEVEL
    #(.WSIZE(4), .USE_LATCH(USE_LATCH))
`endif
    dut (
        .CLK(clk), .EN0(1'b1), .WE0(we), .A0(addr), .Di0(din), .Do0(dout)
    );

    initial begin
        for (addr_bit = 0; addr_bit < $clog2(WORDS); addr_bit = addr_bit+1) begin
            // Set up each write before the low phase, including for latch storage.
            @(posedge clk); #20;
            addr = 0; din = 32'h12345678; we = 4'hf;
            @(posedge clk); #20;
            addr = 1 << addr_bit; din = 32'h87654321;
            @(posedge clk); #20;
            addr = 0; we = 0;
            @(posedge clk); #20;
            if (dout !== 32'h12345678) $fatal(1, "First word read as %h", dout);

            addr = 1 << addr_bit; #20;
            if (dout !== BEFORE_NEXT_EDGE) $fatal(1, "Address bit %0d high-phase read was %h", addr_bit, dout);
            @(negedge clk); #20;
            if (dout !== BEFORE_NEXT_EDGE) $fatal(1, "Address bit %0d low-phase read was %h", addr_bit, dout);
            @(posedge clk); #20;
            if (dout !== 32'h87654321) $fatal(1, "Second word read as %h", dout);
        end
        $display("RAM%0dx32 bank-select read passed (%0d address bits)", WORDS, $clog2(WORDS));
        $finish;
    end
endmodule
