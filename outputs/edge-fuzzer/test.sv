module test;
    bit clk, reset = 1;
    always #5 clk = !clk;
    wire done, fault, masked, complete;
    wire [7:0] trial, misses, branches, best_misses, edited_misses;
    wire [15:0] cycles, best_cycles, edited_cycles;
    wire [31:0] result, pattern, best_pattern;
    engine dut(.*);
    initial begin
        repeat (10) @(negedge clk);
        reset = 0;
        repeat (2000000) begin
            @(posedge clk);
            if (complete) $display("ROW %d %d %08x %d %d %d %d",trial,masked,pattern,result,branches,misses,cycles);
            if (fault) $fatal(1,"Fault pc=%x trial=%d",dut.pc,trial);
            if (done) begin
                $display("BEST %08x %d %d %d %d",best_pattern,best_misses,edited_misses,best_cycles,edited_cycles);
                $finish;
            end
        end
        $fatal(1,"Timeout");
    end
endmodule
