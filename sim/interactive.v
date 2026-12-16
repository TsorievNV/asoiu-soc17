module interactive;
    reg clk=0, reset=1, key_valid=0;
    reg [1:0] key=0;
    wire key_ready, halted, fault;
    wire [63:0] pixels;
    wire [31:0] display;
    soc dut(clk,reset,key_valid,key,key_ready,pixels,display,halted,fault);
    reg [1023:0] firmware;
    reg [127:0] line;
    integer command, status, i;
    task tick;
        begin #1 clk=1; #1 clk=0; end
    endtask
    initial begin
        if (!$value$plusargs("fw=%s", firmware)) $fatal(1,"pass +fw=<hex>");
        $readmemh(firmware,dut.rom);
        tick;
        reset=0;
        forever begin
            if ($fgets(line,32'h80000000) == 0) $finish;
            status=$sscanf(line,"%d",command);
            if (status != 1 || command < 0) $finish;
            if (command > 3) $fatal(1,"invalid command");
            if (command != 0) begin
                while (!key_ready) tick;
                key=command[1:0]-1'b1;
                key_valid=1; tick; key_valid=0;
            end
            for (i=0;i<50;i=i+1) tick;
            $display("FRAME %016h %08h",pixels,display);
            $fflush;
        end
    end
endmodule
