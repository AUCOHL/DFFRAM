// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`ifndef OPENRAM_1RW
`define UNIT_DELAY
`include "sky130_fd_sc_hd.v"
`endif

module single_port_activity;
    reg clk = 0;
    always #8.25 clk = ~clk;
    reg [9:0] addr = 0;
    reg [31:0] din = 0;
    reg [3:0] mask = 0;
    wire [31:0] dout;
    reg [31:0] reference [0:1023];
    reg [31:0] state = 32'h56e1c93b;
    integer i, lane;

`ifdef OPENRAM_1RW
    wire [32:0] macro_dout;
    `RAM_TOP dut (.clk0(clk), .csb0(1'b0), .web0(~|mask), .wmask0(mask),
        .spare_wen0(1'b0), .addr0({1'b0, addr}), .din0({1'b0, din}), .dout0(macro_dout));
    assign dout = macro_dout[31:0];
`elsif ORRAM
    `RAM_TOP dut (.clk(clk), .addr_rw(addr), .we(mask), .D(din), .Q(dout));
`else
    `RAM_TOP dut (.CLK(clk), .EN0(1'b1), .A0(addr), .WE0(mask), .Di0(din), .Do0(dout));
`endif

    function [31:0] advance(input [31:0] value);
        reg [31:0] next_value;
        begin
            next_value = value ^ (value << 13);
            next_value = next_value ^ (next_value >> 17);
            advance = next_value ^ (next_value << 5);
        end
    endfunction

    // Set DFFRAM write controls before its low-phase write gate opens.
    // OpenRAM samples at the rising edge and publishes data after the falling edge.
    task complete_cycle;
        begin
`ifdef OPENRAM_1RW
            @(negedge clk); #4;
`else
            @(posedge clk); #1;
`endif
        end
    endtask

    initial begin
        complete_cycle;
        for (i = 0; i < 1024; i = i + 1) begin
            state = advance(state);
            addr = i; din = state; mask = 4'hf;
            reference[addr] = din;
            complete_cycle;
        end
        $dumpfile("activity.vcd");
        $dumpvars(1, dut);
        for (i = 0; i < 512; i = i + 1) begin
            state = advance(state);
            addr = state[9:0];
            mask = 0;
            if (i % 4 == 0) mask = 1 + (state[15:8] % 15);
            state = advance(state);
            din = state;
            complete_cycle;
            if (mask == 0 && dout !== reference[addr])
                $fatal(1, "Cycle %0d word %0d read %h, expected %h", i, addr, dout, reference[addr]);
            for (lane = 0; lane < 4; lane = lane + 1)
                if (mask[lane]) reference[addr][8*lane+:8] = din[8*lane+:8];
        end
        $display("Passed 512 measured cycles, 128 masked writes, 384 checked reads");
        $finish;
    end
endmodule
