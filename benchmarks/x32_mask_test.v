// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps

// Initialize every word, exercise all byte masks, and read back every address.
module x32_mask_test #(parameter WORDS = 128);
    reg clk = 0, cen;
    reg [$clog2(WORDS)-1:0] addr = 0;
    reg [31:0] din = 0;
    reg [3:0] mask = 0;
    wire [31:0] dout;
    reg [31:0] reference [0:WORDS-1];
    integer i, b;
    always #50 clk = ~clk;

`ifdef OPENRAM_1RW
    // The native SKY130 1RW compiler configuration includes one spare row
    // and one spare column. Use the ordinary 32 data bits and addresses.
    wire [32:0] native_dout;
    `RAM_TOP ram(.clk0(clk), .csb0(cen), .web0(~|mask), .wmask0(mask),
        .spare_wen0(1'b0), .addr0({1'b0, addr}), .din0({1'b0, din}),
        .dout0(native_dout));
    assign dout = native_dout[31:0];
`else
    supply1 vdd;
    supply0 vss;
    gf180_foundry_x32 #(.WORDS(WORDS)) ram(
        .clk(clk), .en(~cen), .addr(addr), .byte_we(mask),
        .din(din), .dout(dout), .VDD(vdd), .VSS(vss));
`endif

    task next_cycle;
        begin
            @(negedge clk);
            // Published OpenRAM models update data 3 ns after this edge.
            #4;
        end
    endtask

    initial begin
        // The GF180 foundry model requires a high-to-low CEN at startup.
        #1 cen = 1;
        next_cycle;
        cen = 0;
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = i;
            mask = 4'hf;
            din = 32'h51cd6427 ^ (i * 32'h30587291);
            reference[i] = din;
            next_cycle;
        end
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = i;
            mask = i[3:0];
            din = ~reference[i];
            for (b = 0; b < 4; b = b + 1)
                if (mask[b]) reference[i][8*b+:8] = din[8*b+:8];
            next_cycle;
        end
        mask = 0;
        for (i = 0; i < WORDS; i = i + 1) begin
            addr = (17 * i) % WORDS;
            next_cycle;
            if (dout !== reference[addr])
                $fatal(1, "address %0d expected %h, got %h", addr, reference[addr], dout);
        end
        $display("Passed all %0d x32 readbacks with all 16 byte masks", WORDS);
        $finish;
    end
endmodule
