// SPDX-License-Identifier: Apache-2.0
// A single synchronous x32 port built from four GF180 foundry SRAMs.
module gf180_foundry_x32 #(parameter WORDS = 128) (
`ifdef USE_POWER_PINS
    inout VDD, VSS,
`endif
    input clk, en,
    input [$clog2(WORDS)-1:0] addr,
    input [3:0] byte_we,
    input [31:0] din,
    output [31:0] dout
);
    wire cen = ~en;
    wire gwen = ~|byte_we;

    genvar lane;
    for (lane = 0; lane < 4; lane = lane + 1) begin : bytes
        wire [7:0] wen = {8{~byte_we[lane]}};
        if (WORDS == 128) begin : depth128
            gf180mcu_fd_ip_sram__sram128x8m8wm1 ram (
`ifdef USE_POWER_PINS
                .VDD(VDD), .VSS(VSS),
`endif
                .CLK(clk), .CEN(cen), .GWEN(gwen), .WEN(wen),
                .A(addr), .D(din[8*lane+:8]), .Q(dout[8*lane+:8])
            );
        end else if (WORDS == 256) begin : depth256
            gf180mcu_fd_ip_sram__sram256x8m8wm1 ram (
`ifdef USE_POWER_PINS
                .VDD(VDD), .VSS(VSS),
`endif
                .CLK(clk), .CEN(cen), .GWEN(gwen), .WEN(wen),
                .A(addr), .D(din[8*lane+:8]), .Q(dout[8*lane+:8])
            );
        end
    end
    if (WORDS != 128 && WORDS != 256) begin
        initial $fatal(1, "gf180_foundry_x32 supports 128 or 256 words");
    end
endmodule
