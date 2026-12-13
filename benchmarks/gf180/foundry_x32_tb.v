// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps

// Four foundry x8 macros sharing one address and clock form a single x32 port.
module foundry_x32_tb #(parameter WORDS = 128);
    reg clk = 0, cen;
    reg [$clog2(WORDS)-1:0] addr = 0;
    reg [31:0] din = 0;
    reg [3:0] mask = 0;
    wire [31:0] dout;
    supply1 vdd;
    supply0 vss;
    reg [31:0] reference [0:WORDS-1];
    integer i, b;
    always #50 clk = ~clk;

    genvar lane;
    for (lane = 0; lane < 4; lane = lane + 1) begin : bytes
        `FOUNDRY_SRAM ram(.CLK(clk), .CEN(cen), .GWEN(~|mask),
            .WEN({8{~mask[lane]}}), .A(addr), .D(din[8*lane+:8]),
            .Q(dout[8*lane+:8]), .VDD(vdd), .VSS(vss));
    end

    initial begin
        // The supplied model requires a high-to-low CEN transition at startup.
        #1 cen = 1;
        @(negedge clk);
        cen = 0;
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = i;
            mask = 4'hf;
            din = 32'h51cd6427 ^ (i * 32'h30587291);
            reference[i] = din;
            @(negedge clk);
        end
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = i;
            mask = i[3:0];
            din = ~reference[i];
            for (b = 0; b < 4; b = b + 1)
                if (mask[b]) reference[i][8*b+:8] = din[8*b+:8];
            @(negedge clk);
        end
        mask = 0;
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = (17 * i) % WORDS;
            @(negedge clk);
            if (dout !== reference[addr])
                $fatal(1, "address %0d expected %h, got %h", addr, reference[addr], dout);
        end
        $display("Four foundry lanes passed all %0d x32 readbacks with all 16 byte masks", WORDS);
        $finish;
    end
endmodule
