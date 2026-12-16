module soc(input wire clk, reset, key_valid, input wire [1:0] key,
    output wire key_ready, output reg [63:0] pixels,
    output reg [31:0] display, output wire halted, fault);
    reg [31:0] rom [0:255];
    reg [31:0] ram [0:255];
    reg [31:0] cycles;
    reg [31:0] cache [0:7];
    reg [4:0] tag [0:7];
    reg [7:0] present;
    reg [1:0] miss_wait;
    wire [7:0] pc;
    wire [2:0] idx = pc[2:0];
    wire hit = present[idx] && tag[idx] == pc[7:3];
    wire [15:0] addr;
    wire [31:0] wdata;
    reg [31:0] rdata;
    wire rd, wr;
    cpu core(clk, reset, cache[idx], hit, pc, addr, wdata, rd, wr, rdata, halted, fault);

    // Events are accepted only on valid/ready and removed by a committed LOAD.
    reg [1:0] fifo [0:7];
    reg [2:0] head, tail;
    reg [3:0] count;
    wire pop = rd && addr == 16'hff00 && count != 0;
    wire push = key_valid && key_ready;
    assign key_ready = count < 8;
    always @* begin
        rdata = 0;
        if (addr < 256) rdata = ram[addr[7:0]];
        else case (addr)
            16'hff00: if (count != 0) rdata = {29'd0,1'b1,fifo[head]};
            16'hff01: rdata = cycles;
            16'hff02: rdata = display;
            default: ;
        endcase
    end

    // RAM is initialized by the testbench or written by the firmware.
    always @(posedge clk) begin
        if (reset) begin
            cycles <= 0;
            display <= 0;
            pixels <= 0;
            head <= 0;
            tail <= 0;
            count <= 0;
            present <= 0;
            miss_wait <= 0;
        end else begin
            cycles <= cycles + 1;
            if (!halted && !hit) begin
                if (miss_wait == 2) begin
                    cache[idx] <= rom[pc];
                    tag[idx] <= pc[7:3];
                    present[idx] <= 1;
                    miss_wait <= 0;
                end else miss_wait <= miss_wait + 1'b1;
            end else miss_wait <= 0;
            if (push) begin fifo[tail] <= key; tail <= tail + 1'b1; end
            if (pop) head <= head + 1'b1;
            case ({push,pop})
                2'b10: count <= count + 1'b1;
                2'b01: count <= count - 1'b1;
                default: ;
            endcase
            if (wr) begin
                if (addr < 256) ram[addr[7:0]] <= wdata;
                else if (addr == 16'hff02) display <= wdata;
                else if (addr >= 16'hff10 && addr <= 16'hff17)
                    pixels[8*addr[2:0] +: 8] <= wdata[7:0];
            end
        end
    end
endmodule
