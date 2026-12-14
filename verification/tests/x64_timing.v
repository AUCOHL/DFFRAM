// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY #1
`include "sky130_fd_sc_hd.v"

module x64_timing #(parameter WORDS=32, USE_LATCH=1);
    localparam AW = $clog2(WORDS);
    reg clk=0, en0=0, en1=0;
    reg [AW-1:0] a0=0, a1=0;
    reg [7:0] we=0;
    reg [63:0] din=0, reference [0:WORDS-1];
    wire [63:0] q0, q1;
    integer i;

    always #50 clk = ~clk;
    `DFFRAM_TEST_RAM
`ifndef DFFRAM_GATE_LEVEL
    #(.WSIZE(8), .USE_LATCH(USE_LATCH))
`endif
    dut (.CLK(clk), .EN0(en0), .A0(a0), .Di0(din), .WE0(we), .Do0(q0)
`ifdef DFFRAM_X64_DUAL
         , .EN1(en1), .A1(a1), .Do1(q1)
`endif
    );

    task cycle(input [AW-1:0] write_addr, read_addr, input enable0, enable1,
               input [7:0] mask, input [63:0] data);
        integer byte_index;
        reg [63:0] expected0, expected1;
        begin
            a0=write_addr; a1=read_addr; en0=enable0; en1=enable1; we=mask; din=data;
            expected0 = en0 ? reference[a0] : 0;
            expected1 = en1 ? reference[a1] : 0;
            // The write latches are transparent in the low phase before the output register samples.
            if (USE_LATCH && en0 && en1 && a0 == a1)
                for (byte_index=0; byte_index<8; byte_index=byte_index+1)
                    if (we[byte_index]) expected1[8*byte_index+:8] = din[8*byte_index+:8];
            @(posedge clk); #20;
            if ((!en0 || !we) && q0 !== expected0)
                $fatal(1, "Port 0 address %0d returned %h, expected %h", a0, q0, expected0);
`ifdef DFFRAM_X64_DUAL
            if (q1 !== expected1)
                $fatal(1, "Port 1 address %0d returned %h, expected %h", a1, q1, expected1);
`endif
            for (byte_index=0; byte_index<8; byte_index=byte_index+1)
                if (en0 && we[byte_index])
                    reference[a0][8*byte_index+:8] = data[8*byte_index+:8];
        end
    endtask

    initial begin
        if ($bits(dut.Di0) != 64 || $bits(dut.WE0) != 8 || $bits(dut.A0) != AW)
            $fatal(1, "Expected a %0dx64 RAM with eight write enables", WORDS);
        @(posedge clk); #20;
        for (i=0; i<WORDS; i=i+1)
            cycle(i, 0, 1, 0, 8'hff, 64'h7541230189abcdef ^ (64'ha95368018c32e71b*i));
        for (i=0; i<(WORDS>256 ? WORDS : 256); i=i+1) begin
            cycle(i, ~i, 1, 1, i[7:0], ~reference[i%WORDS]);
            cycle(i, i, 1, 1, 0, 0);
`ifdef DFFRAM_X64_DUAL
            cycle(i, i, 1, 1, 8'h55, ~reference[i%WORDS]);
            cycle(i, i, 1, 1, 0, 0);
`endif
            cycle(i, ~i, 0, 1, 8'hff, ~reference[i%WORDS]);
            cycle(i, i, 1, 0, 0, 0);
        end
        $display("RAM%0dx64 passed every address and all 256 byte masks", WORDS);
        $finish;
    end
endmodule
