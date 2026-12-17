module sort_view;
    reg clk=0, reset=1;
    wire key_ready, halted, fault;
    wire [63:0] pixels;
    wire [31:0] display;
    soc dut(clk,reset,1'b0,2'b0,key_ready,pixels,display,halted,fault);
    reg [127:0] line;
    integer size, index, input_word;
    task tick;
        begin #1 clk=1; #1 clk=0; end
    endtask
    task snapshot;
        input integer address;
        begin
            $write("SORT %0d %0d %0d %0d",dut.cycles,halted,fault,address);
            for (index=1;index<=size;index=index+1)
                $write(" %0d",$signed(dut.ram[index]));
            $display("");
            $fflush;
        end
    endtask
    initial begin
        if ($fgets(line,32'h80000000)==0 || $sscanf(line,"%d",size)!=1)
            $fatal(1,"expected array size");
        if (size<0 || size>16) $fatal(1,"array size outside demo range");
        $readmemh("fw/sort.hex",dut.rom);
        dut.ram[0]=size;
        for (index=1;index<=size;index=index+1) begin
            if ($fgets(line,32'h80000000)==0 || $sscanf(line,"%d",input_word)!=1)
                $fatal(1,"expected array element");
            dut.ram[index]=input_word;
        end
        tick;
        reset=0;
        snapshot(0);
        while (!halted && dut.cycles<10000) begin : execute
            integer address;
            address=0;
            if (dut.wr && dut.addr>=1 && dut.addr<=size &&
                dut.ram[dut.addr]!==dut.wdata)
                address=dut.addr;
            tick;
            if (address!=0 || halted) snapshot(address);
        end
        if (!halted || fault) $fatal(1,"sort did not complete successfully");
        $finish;
    end
endmodule
