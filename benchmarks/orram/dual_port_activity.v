// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY
`include "sky130_fd_sc_hd.v"

// Use the same transactions and 16.5 ns clock on each flattened gate netlist.
module dual_port_activity #(parameter WORDS = 128, CYCLES = 512);
    localparam AW = $clog2(WORDS);
    reg clk = 0;
    always #8.25 clk = ~clk;
    reg [AW-1:0] a0 = 0, a1 = 0;
    reg [31:0] data = 0;
    reg [3:0] mask = 0;
    wire [31:0] q0, q1;
    reg [31:0] mem [0:WORDS-1];
    reg [31:0] state = 32'h56e1c93b;
    reg [31:0] expected0, expected1;
    integer i, b;

`ifdef ORRAM
    `RAM_TOP dut (.clk(clk), .addr_rw(a0), .addr_r0(a1), .D(data),
`ifdef REGISTERED_ORRAM
        .EN0(1'b1), .EN1(1'b1),
`endif
        .we(mask), .Q0(q0), .Q1(q1));
`else
    `RAM_TOP dut (.CLK(clk), .A0(a0), .A1(a1), .Di0(data), .EN0(1'b1),
        .EN1(1'b1), .WE0(mask), .Do0(q0), .Do1(q1));
`endif

    function [31:0] advance(input [31:0] x);
        reg [31:0] y;
        begin
            y = x ^ (x << 13);
            y = y ^ (y >> 17);
            advance = y ^ (y << 5);
        end
    endfunction

    initial begin
        // Launch just after a rising edge so the latch write gate sees the
        // byte mask before the falling edge. Check after the next rising edge.
        @(posedge clk); #1;
        for (i = 0; i < WORDS; i = i + 1) begin
            state = advance(state);
            a0 = i; a1 = ~a0; mask = 4'hf; data = state; mem[a0] = data;
            @(posedge clk); #1;
        end
        $dumpfile("activity.vcd");
        $dumpvars(1, dut);
        for (i = 0; i < CYCLES; i = i + 1) begin
            state = advance(state);
            a0 = state[AW-1:0]; a1 = state[16+:AW];
            if (a1 == a0) a1 = a1 + 1'b1;
            mask = 0;
            if (i % 4 == 0) mask = 1 + (state[15:8] % 15);
            state = advance(state);
            data = state;
            expected0 = mem[a0]; expected1 = mem[a1];
            @(posedge clk); #1;
            if (mask == 0 && q0 !== expected0)
                $fatal(1, "Cycle %0d port 0 addr=%0d expected=%h got=%h",
                    i, a0, expected0, q0);
            if (q1 !== expected1)
                $fatal(1, "Cycle %0d port 1 addr=%0d expected=%h got=%h, port 0 addr=%0d mask=%h data=%h",
                    i, a1, expected1, q1, a0, mask, data);
            for (b = 0; b < 4; b = b + 1)
                if (mask[b]) mem[a0][8*b+:8] = data[8*b+:8];
        end
        $display("Passed %0d measured cycles, %0d writes, %0d reads",
            CYCLES, CYCLES/4, 2*CYCLES-CYCLES/4);
        $finish;
    end
endmodule
