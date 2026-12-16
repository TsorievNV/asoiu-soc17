module cpu(input wire clk, reset, input wire [31:0] instruction,
    input wire ready, output reg [7:0] pc,
    output wire [15:0] addr, output wire [31:0] wdata,
    output wire read_en, write_en, input wire [31:0] rdata,
    output reg halted, fault);
    reg [31:0] regs [0:15];
    reg [31:0] ir;
    reg valid;
    wire [7:0] op = ir[31:24];
    wire [3:0] a = ir[23:20], b = ir[19:16], c = ir[15:12];
    wire [15:0] imm = ir[15:0];
    wire [31:0] x = regs[b], y = regs[c];
    wire take = valid && ((op == 8'h0a && regs[a] == x) ||
                          (op == 8'h0b && $signed(regs[a]) < $signed(x)) ||
                           op == 8'h0c);
    assign addr = x[15:0] + imm;
    assign wdata = regs[a];
    assign read_en = valid && !halted && op == 8'h08;
    assign write_en = valid && !halted && op == 8'h09;
    wire [23:0] decay;
    genvar j;
    generate for (j=0; j<3; j=j+1) begin: lanes
        wire [7:0] value = x[8*j +: 8];
        assign decay[8*j +: 8] = value < imm[7:0] ? 8'd0 : value - imm[7:0];
    end endgenerate

    integer i;
    always @(posedge clk) begin
        if (reset) begin
            pc <= 0;
            ir <= 0;
            valid <= 0;
            halted <= 0;
            fault <= 0;
            for (i=0;i<16;i=i+1) regs[i] <= 0;
        end else if (!halted) begin
            // A miss stalls fetch. The instruction already in execute retires once.
            valid <= ready && !take;
            if (take) pc <= imm[7:0];
            else if (ready) begin
                ir <= instruction;
                pc <= pc + 1'b1;
            end
            if (valid) begin
                case (op)
                    8'h00, 8'h09, 8'h0a, 8'h0b, 8'h0c: ;
                    8'h01: regs[a] <= {{16{imm[15]}},imm};
                    8'h02: regs[a] <= x + y;
                    8'h03: regs[a] <= x - y;
                    8'h04: regs[a] <= x & y;
                    8'h05: regs[a] <= x | y;
                    8'h06: regs[a] <= x ^ y;
                    8'h07: regs[a] <= x + {{16{imm[15]}},imm};
                    8'h08: regs[a] <= rdata;
                    8'h0d: regs[a] <= x << imm[4:0];
                    8'h0e: regs[a] <= {8'd0,decay};
                    8'h0f: regs[a] <= ~x;
                    8'hff: halted <= 1;
                    default: begin halted <= 1; fault <= 1; end
                endcase
            end
        end
    end
endmodule
