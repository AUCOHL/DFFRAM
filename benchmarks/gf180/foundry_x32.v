// SPDX-License-Identifier: Apache-2.0
// A single synchronous x32 port built from byte-wide GF180 foundry SRAMs.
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

    genvar lane, bank, bank_lane;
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
    if (WORDS == 1024) begin : depth1024
        reg read_bank;
        wire [31:0] bank_data [0:1];
        always @(posedge clk) if (en) read_bank <= addr[9];
        assign dout = bank_data[read_bank];

        for (bank = 0; bank < 2; bank = bank + 1) begin : banks
            localparam BANK_ID = (bank == 1);
            wire bank_cen = cen || addr[9] != BANK_ID;
            for (bank_lane = 0; bank_lane < 4; bank_lane = bank_lane + 1) begin : bytes
                gf180mcu_fd_ip_sram__sram512x8m8wm1 ram (
`ifdef USE_POWER_PINS
                    .VDD(VDD), .VSS(VSS),
`endif
                    .CLK(clk), .CEN(bank_cen), .GWEN(gwen), .WEN({8{~byte_we[bank_lane]}}),
                    .A(addr[8:0]), .D(din[8*bank_lane+:8]), .Q(bank_data[bank][8*bank_lane+:8])
                );
            end
        end
    end else if (WORDS != 128 && WORDS != 256) begin
        initial $fatal(1, "gf180_foundry_x32 supports 128, 256 or 1024 words");
    end
endmodule
