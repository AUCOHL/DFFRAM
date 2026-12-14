// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
module model_trace #(parameter WORDS=32, LATCH=1);
    reg clk=0, en0=0, en1=0;
    reg [$clog2(WORDS)-1:0] a0=0, a1=0;
    reg [1:0] we=0;
    reg [15:0] di=0;
    wire [15:0] q0, q1;
    `DFFRAM_TEST_RAM #(.WSIZE(2), .USE_LATCH(LATCH)) dut
        (.CLK(clk), .A0(a0), .WE0(we), .EN0(en0), .Di0(di), .Do0(q0)
`ifdef TEST_DUAL
         , .A1(a1), .EN1(en1), .Do1(q1)
`endif
        );
    always #50 clk = ~clk;
    integer i;
    initial begin
        for (i=0; i<WORDS+64; i=i+1) begin
            @(posedge clk); #12;
            a0=i%WORDS; a1=(i%3==0) ? a0 : (i*5+1)%WORDS;
            en0=i<WORDS || i%5!=0; en1=i%7!=0;
            we=i<WORDS ? 2'b11 : i[1:0];
            di=16'h9e37*(i+1); #12;
            $display("TRACE high %h %h",q0,q1);
            @(negedge clk); #12;
            $display("TRACE low %h %h",q0,q1);
            di=~di; #12;
            $display("TRACE data %h %h",q0,q1);
            @(posedge clk); #12;
            $display("TRACE capture %h %h",q0,q1);
        end
        $finish;
    end
endmodule
