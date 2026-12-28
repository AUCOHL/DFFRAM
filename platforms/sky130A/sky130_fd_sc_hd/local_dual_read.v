// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// The two ports share the storage latch, with a separate one-hot read tree
// per port. A disabled tree produces zero without driving a floating bus.
module DFFRAM_LOCAL_1RW1R #(parameter WORDS=128) (
    input wire CLK, EN0, EN1,
    input wire [3:0] WE0,
    input wire [$clog2(WORDS)-1:0] A0, A1,
    input wire [31:0] Di0,
    output wire [31:0] Do0, Do1
);
    localparam BANKS = WORDS/32;
    wire root_clk;
    wire [1:0] enables;
    wire [6:0] addr [0:1];
    wire [BANKS-1:0] bank_en [0:1];
    wire [31:0] bank_data [0:2*BANKS-1];
    wire [31:0] read_data [0:1];
    wire [31:0] din;
    wire [3:0] we;
    wire [1:0] read_clk;
    wire [3:0] we_data;
    wire [1:0] branch_clk;
    wire [31:0] branch_data [0:1];
    wire [3:0] branch_we [0:1];
    wire [4:0] branch_addr [0:3];

    sky130_fd_sc_hd__clkbuf_16 ROOT (.A(CLK), .X(root_clk));
    sky130_fd_sc_hd__buf_8 WE[3:0] (.A(WE0), .X(we));
    sky130_fd_sc_hd__buf_8 EN[1:0] (.A({EN1, EN0}), .X(enables));
    sky130_fd_sc_hd__buf_8 ADDR0[6:0] (.A(A0[6:0]), .X(addr[0]));
    sky130_fd_sc_hd__buf_8 ADDR1[6:0] (.A(A1[6:0]), .X(addr[1]));

    genvar p, b, s, w, k, j, i;
    generate
        for (k=0; k<4; k=k+1) begin : BYTE
            sky130_fd_sc_hd__buf_4 MASK (.A(we[k]), .X(we_data[k]));
        end
        for (i=0; i<32; i=i+1) begin : BIT
            sky130_fd_sc_hd__and2_4 DATA (.A(Di0[i]), .B(we_data[i/8]), .X(din[i]));
        end
        for (p=0; p<2; p=p+1) begin : PORT
            if (BANKS == 4) begin : FOUR
                DFFRAM_LOCAL_DEC2 DECODE (.EN(enables[p]), .A(addr[p][6:5]), .SEL(bank_en[p]));
            end else begin : EIGHT
                wire high;
                sky130_fd_sc_hd__buf_4 HIGH (.A(p ? A1[7] : A0[7]), .X(high));
                DFFRAM_LOCAL_DEC DECODE (.EN(enables[p]), .A({high,addr[p][6:5]}), .SEL(bank_en[p]));
            end
            sky130_fd_sc_hd__clkbuf_8 CLKBUF (.A(root_clk), .X(read_clk[p]));
            for (k=0; k<4; k=k+1) begin : BYTE
                wire capture;
                sky130_fd_sc_hd__clkbuf_4 CAPTURE (.A(read_clk[p]), .X(capture));
                for (j=0; j<8; j=j+1) begin : BIT
                    localparam N = k*8+j;
                    localparam BASE = p*BANKS;
                    wire q;
                    if (BANKS == 4) begin : FOUR
                        sky130_fd_sc_hd__or4_4 MERGE (
                            .A(bank_data[BASE][N]), .B(bank_data[BASE+1][N]),
                            .C(bank_data[BASE+2][N]), .D(bank_data[BASE+3][N]), .X(q));
                    end else begin : EIGHT
                        wire [1:0] half_data;
                        for (b=0; b<2; b=b+1) begin : HALF
                            localparam H = BASE+b*4;
                            sky130_fd_sc_hd__or4_4 MERGE (
                                .A(bank_data[H][N]), .B(bank_data[H+1][N]),
                                .C(bank_data[H+2][N]), .D(bank_data[H+3][N]), .X(half_data[b]));
                        end
                        sky130_fd_sc_hd__or2_4 COMBINE (.A(half_data[0]), .B(half_data[1]), .X(q));
                    end
                    sky130_fd_sc_hd__dfxtp_4 OUT (.D(q), .CLK(capture), .Q(read_data[p][N]));
                end
            end
        end

        // Limit the span of the high-fanout input buses to 128 words.
        if (BANKS == 8) begin : REPEATERS
            for (b=0; b<2; b=b+1) begin : HALF
                sky130_fd_sc_hd__clkbuf_16 CLOCK (.A(root_clk), .X(branch_clk[b]));
                for (p=0; p<2; p=p+1) begin : PORT
                    sky130_fd_sc_hd__buf_8 ADDR[4:0] (.A(addr[p][4:0]), .X(branch_addr[2*b+p]));
                end
                for (k=0; k<4; k=k+1) begin : BYTE
                    sky130_fd_sc_hd__buf_8 WRITE (.A(we[k]), .X(branch_we[b][k]));
                end
                for (i=0; i<32; i=i+1) begin : BIT
                    sky130_fd_sc_hd__buf_8 DATA (.A(din[i]), .X(branch_data[b][i]));
                end
            end
        end

        for (b=0; b<BANKS; b=b+1) begin : BANK
            localparam H = b/4;
            wire [4:0] a [0:1];
            wire [3:0] active [0:1];
            wire [1:0] selected;
            wire [31:0] slice_data [0:7];
            wire [31:0] data_n;
            wire [3:0] byte_we;
            wire phase;

            // Balance address decode against the falling-edge write gates.
            // The delay is confined to the write branch, ahead of the inverter.
            if (BANKS == 4) begin : WRITE_CLOCK
                wire delayed;
                sky130_fd_sc_hd__clkdlybuf4s50_2 DELAY (.A(root_clk), .X(delayed));
                sky130_fd_sc_hd__clkinv_8 PHASE (.A(delayed), .Y(phase));
            end else begin : DIRECT_CLOCK
                sky130_fd_sc_hd__clkinv_8 PHASE (.A(branch_clk[H]), .Y(phase));
            end
            for (p=0; p<2; p=p+1) begin : PORT
                sky130_fd_sc_hd__buf_4 A[4:0] (
                    .A(BANKS == 4 ? addr[p][4:0] : branch_addr[2*H+p]), .X(a[p]));
                sky130_fd_sc_hd__buf_8 SELECT (.A(bank_en[p][b]), .X(selected[p]));
                DFFRAM_LOCAL_DEC2 DEC (.EN(selected[p]), .A(a[p][4:3]), .SEL(active[p]));
                for (i=0; i<32; i=i+1) begin : BIT
                    sky130_fd_sc_hd__or4_4 MERGE (
                        .A(slice_data[4*p][i]), .B(slice_data[4*p+1][i]),
                        .C(slice_data[4*p+2][i]), .D(slice_data[4*p+3][i]),
                        .X(bank_data[p*BANKS+b][i]));
                end
            end
            for (k=0; k<4; k=k+1) begin : BYTE
                wire enabled;
                sky130_fd_sc_hd__buf_4 WRITE (
                    .A(BANKS == 4 ? we[k] : branch_we[H][k]), .X(byte_we[k]));
                sky130_fd_sc_hd__buf_4 ENABLE (.A(selected[0]), .X(enabled));
                for (j=0; j<8; j=j+1) begin : BIT
                    localparam N = k*8+j;
                    sky130_fd_sc_hd__nand2_4 MASK (
                        .A(BANKS == 4 ? din[N] : branch_data[H][N]), .B(enabled), .Y(data_n[N]));
                end
            end
            for (s=0; s<4; s=s+1) begin : SLICE
                wire [7:0] word_sel [0:1];
                wire [31:0] data_in;
                wire [31:0] stored [0:7];
                wire [3:0] write;
                wire [3:0] select0 [0:7];
                wire [3:0] select1 [0:7];
                wire slice_clk;
                sky130_fd_sc_hd__dlclkp_4 CLOCK (.CLK(phase), .GATE(active[0][s]), .GCLK(slice_clk));
                for (p=0; p<2; p=p+1) begin : PORT
                    wire [2:0] local_addr;
                    wire enable;
                    sky130_fd_sc_hd__buf_4 ADDRESS[2:0] (.A(a[p][2:0]), .X(local_addr));
                    sky130_fd_sc_hd__buf_4 EN (.A(active[p][s]), .X(enable));
                    DFFRAM_LOCAL_DEC DECODE (.EN(enable), .A(local_addr), .SEL(word_sel[p]));
                end
                for (k=0; k<4; k=k+1) begin : BYTE
                    sky130_fd_sc_hd__buf_4 WE (.A(byte_we[k]), .X(write[k]));
                end
                for (w=0; w<8; w=w+1) begin : WORD
                    wire word_clk;
                    sky130_fd_sc_hd__dlclkp_4 CLOCK (.CLK(slice_clk), .GATE(word_sel[0][w]), .GCLK(word_clk));
                    for (k=0; k<4; k=k+1) begin : BYTE
                        wire gate;
                        sky130_fd_sc_hd__buf_4 SEL0 (.A(word_sel[0][w]), .X(select0[w][k]));
                        sky130_fd_sc_hd__buf_4 SEL1 (.A(word_sel[1][w]), .X(select1[w][k]));
                        sky130_fd_sc_hd__dlclkp_2 CG (.CLK(word_clk), .GATE(write[k]), .GCLK(gate));
                        for (j=0; j<8; j=j+1) begin : BIT
                            localparam N = k*8+j;
                            sky130_fd_sc_hd__dlxtp_1 STORAGE (.D(data_in[N]), .GATE(gate), .Q(stored[w][N]));
                        end
                    end
                end
                for (i=0; i<32; i=i+1) begin : BIT
                    sky130_fd_sc_hd__inv_2 DATA (.A(data_n[i]), .Y(data_in[i]));
                    for (p=0; p<2; p=p+1) begin : PORT
                        wire [3:0] pair_n;
                        for (j=0; j<4; j=j+1) begin : PAIR
                            sky130_fd_sc_hd__a22oi_1 READ (
                                .A1(stored[2*j][i]), .A2(p ? select1[2*j][i/8] : select0[2*j][i/8]),
                                .B1(stored[2*j+1][i]), .B2(p ? select1[2*j+1][i/8] : select0[2*j+1][i/8]),
                                .Y(pair_n[j]));
                        end
                        sky130_fd_sc_hd__nand4_2 GROUP (
                            .A(pair_n[0]), .B(pair_n[1]), .C(pair_n[2]), .D(pair_n[3]),
                            .Y(slice_data[p*4+s][i]));
                    end
                end
            end
        end
    endgenerate
    assign Do0 = read_data[0];
    assign Do1 = read_data[1];
endmodule

module DFFRAM_LOCAL_DEC2(input wire EN, input wire [1:0] A, output wire [3:0] SEL);
    sky130_fd_sc_hd__nor3b_4  D0 (.A(A[0]), .B(A[1]), .C_N(EN), .Y(SEL[0]));
    sky130_fd_sc_hd__and3b_4  D1 (.A_N(A[1]), .B(A[0]), .C(EN), .X(SEL[1]));
    sky130_fd_sc_hd__and3b_4  D2 (.A_N(A[0]), .B(A[1]), .C(EN), .X(SEL[2]));
    sky130_fd_sc_hd__and3_4   D3 (.A(A[1]), .B(A[0]), .C(EN), .X(SEL[3]));
endmodule

module DFFRAM_LOCAL_DEC(input wire EN, input wire [2:0] A, output wire [7:0] SEL);
    wire low;
    sky130_fd_sc_hd__inv_2 ZERO (.A(A[0]), .Y(low));
    sky130_fd_sc_hd__and4bb_4 D0 (.A_N(A[2]), .B_N(A[1]), .C(low), .D(EN), .X(SEL[0]));
    sky130_fd_sc_hd__and4bb_4 D1 (.A_N(A[2]), .B_N(A[1]), .C(A[0]), .D(EN), .X(SEL[1]));
    sky130_fd_sc_hd__and4bb_4 D2 (.A_N(A[2]), .B_N(A[0]), .C(A[1]), .D(EN), .X(SEL[2]));
    sky130_fd_sc_hd__and4b_4  D3 (.A_N(A[2]), .B(A[1]), .C(A[0]), .D(EN), .X(SEL[3]));
    sky130_fd_sc_hd__and4bb_4 D4 (.A_N(A[0]), .B_N(A[1]), .C(A[2]), .D(EN), .X(SEL[4]));
    sky130_fd_sc_hd__and4b_4  D5 (.A_N(A[1]), .B(A[0]), .C(A[2]), .D(EN), .X(SEL[5]));
    sky130_fd_sc_hd__and4b_4  D6 (.A_N(A[0]), .B(A[1]), .C(A[2]), .D(EN), .X(SEL[6]));
    sky130_fd_sc_hd__and4_4   D7 (.A(A[0]), .B(A[1]), .C(A[2]), .D(EN), .X(SEL[7]));
endmodule
