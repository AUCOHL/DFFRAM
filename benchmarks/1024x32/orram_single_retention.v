// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`define UNIT_DELAY
`include "sky130_fd_sc_hd.v"

module orram_single_retention #(parameter MASK_PASSES = 1);
    reg clk = 0;
    reg [9:0] addr = 0;
    reg [31:0] din = 0;
    reg [3:0] we = 0;
    wire [31:0] dout;
    reg [31:0] reference [0:1023];
    integer i, mask_round;
    always #8.25 clk = ~clk;
    RAM1024x32 dut (.clk(clk), .addr_rw(addr), .we(we), .D(din), .Q(dout));

    task write_word(input [9:0] a, input [31:0] d, input [3:0] mask);
        integer lane;
        begin
            @(negedge clk); #1;
            addr = a; din = d; we = mask;
            for (lane = 0; lane < 4; lane = lane + 1)
                if (mask[lane]) reference[a][lane*8+:8] = d[lane*8+:8];
            @(posedge clk); #2;
        end
    endtask

    task check_word(input [9:0] a);
        begin
            @(negedge clk); #1;
            addr = a; din = 32'hdeadbeef; we = 0;
            @(posedge clk); #2;
            if (dout !== reference[a])
                $fatal(1, "word %0d with writes disabled: expected %h, got %h", a, reference[a], dout);
        end
    endtask

    initial begin
        write_word(0, 32'h12345678, 4'hf);
        write_word(1023, 32'h9abcdef0, 4'hf);
        check_word(0);
        check_word(1023);
        for (i = 0; i < 1024; i = i + 1)
            write_word(i, 32'h51cd6427 ^ (i * 32'h30587291), 4'hf);
        for (i = 0; i < 1024; i = i + 1)
            check_word(i);
        if (MASK_PASSES < 1 || MASK_PASSES > 16)
            $fatal(1, "MASK_PASSES must be between 1 and 16");
        for (mask_round = 0; mask_round < MASK_PASSES; mask_round = mask_round + 1) begin
            for (i = 0; i < 1024; i = i + 1)
                write_word(i, ~reference[i], i + mask_round);
            for (i = 0; i < 1024; i = i + 1)
                check_word((17*i) % 1024);
        end
        $display("PASS 1024x32 native 1RW retention, full-word and masked readbacks at every address");
        $display("Passed %0d masked writes and readbacks", 1024 * MASK_PASSES);
        $finish;
    end
endmodule
