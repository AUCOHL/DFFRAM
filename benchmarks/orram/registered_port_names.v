// SPDX-License-Identifier: Apache-2.0
// Pin aliases for exercising the physically registered ORRAM with DFFRAM's testbench.
module registered_port_names (
    input CLK, EN0, EN1,
    input [$clog2(`ORRAM_WORDS)-1:0] A0, A1,
    input [3:0] WE0,
    input [31:0] Di0,
    output [31:0] Do0, Do1
);
    `ORRAM_TOP core (.clk(CLK), .EN0(EN0), .EN1(EN1), .addr_rw(A0), .addr_r0(A1),
        .we(WE0), .D(Di0), .Q0(Do0), .Q1(Do1));
endmodule
