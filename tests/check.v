module check;
    reg clk=0, reset=1, key_valid=0;
    reg [1:0] key=0;
    wire key_ready, halted, fault;
    wire [63:0] pixels;
    wire [31:0] display;
    soc dut(clk,reset,key_valid,key,key_ready,pixels,display,halted,fault);
    integer i, n, pops, held;
    reg [31:0] stopped;
    task tick;
        begin
            #1;
            if (!reset && dut.pop) pops=pops+1;
            clk=1;
            #1 clk=0;
        end
    endtask
    task step;
        input integer count;
        integer j;
        begin for(j=0;j<count;j=j+1) tick; end
    endtask
    task reboot;
        begin reset=1; tick; reset=0; pops=0; end
    endtask
    task event_key;
        input [1:0] code;
        begin
            if (!key_ready) $fatal(1,"FIFO full");
            key=code; key_valid=1; tick; key_valid=0;
        end
    endtask
    task sort_case;
        input integer which;
        begin
            reboot;
            case(which)
                0: begin
                    dut.ram[0]=6;
                    dut.ram[1]=7; dut.ram[2]=-2; dut.ram[3]=0;
                    dut.ram[4]=7; dut.ram[5]=32'h80000000; dut.ram[6]=3;
                end
                1: begin dut.ram[0]=0; dut.ram[1]=17; end
                2: begin dut.ram[0]=1; dut.ram[1]=-9; end
            endcase
            for(n=0;n<2000 && !halted;n=n+1) tick;
            if (!halted || fault) $fatal(1,"sort failed to halt");
            if (which == 0 && (dut.ram[1] !== 32'h80000000 ||
              dut.ram[2] !== 32'hfffffffe || dut.ram[3] !== 0 ||
              dut.ram[4] !== 3 || dut.ram[5] !== 7 || dut.ram[6] !== 7))
                $fatal(1,"sorting output");
            if (which == 1 && dut.ram[1] !== 17) $fatal(1,"empty array");
            if (which == 2 && dut.ram[1] !== -9) $fatal(1,"single element");
            $display("PASS sort case %0d, cycles=%0d",which,n);
        end
    endtask
    initial begin
        if ($test$plusargs("vcd")) begin
            $dumpfile("build/soc17.vcd");
            $dumpvars(0,check);
        end
        $readmemh("fw/sort.hex",dut.rom);
        for(i=0;i<3;i=i+1) sort_case(i);

        $readmemh("fw/stopwatch.hex",dut.rom);
        reboot;
        // Cold cache waits for the first instruction while both events arrive.
        if (dut.hit) $fatal(1,"expected cold miss");
        event_key(0); event_key(1);
        step(350);
        stopped=display;
        if (pops != 2 || stopped == 0) $fatal(1,"lost/reordered start and stop");
        step(250);
        if (display !== stopped) $fatal(1,"stop must hold value");
        event_key(2); step(180);
        if (display !== 0 || pops != 3) $fatal(1,"reset or extra FIFO pop");
        event_key(0); step(180);
        if (display == 0 || pops != 4) $fatal(1,"restart");
        $display("PASS stopwatch and FIFO, stop=%0d ticks",stopped);

        $readmemh("fw/pet.hex",dut.rom);
        reboot; step(280);
        if (display !== 32'h00080808 || pixels === 0) $fatal(1,"pet startup");
        step(1900);
        if (display !== 32'h00070707 || pixels[31:24] !== 8'd66)
            $fatal(1,"decay or animation");
        event_key(0); step(220);
        if (display !== 32'h00070708) $fatal(1,"feed");
        event_key(1); step(220);
        if (display !== 32'h00070808) $fatal(1,"rest");
        event_key(2); step(220);
        if (display !== 32'h00080808 || pops != 3) $fatal(1,"play");
        step(21000);
        if (display !== 0 || fault || halted) $fatal(1,"saturation or game loop");
        $display("PASS pet, independent controls, animation and saturation");
        $finish;
    end
endmodule
