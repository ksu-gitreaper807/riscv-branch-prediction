module testbench;
    bit clk, step_button, reset_button, trace_switch;
    wire [5:0] led;
    wire [3:0] digit;
    wire [6:0] seg;
    wire dp;
    edge_demo #(.DEBOUNCE_BITS(2)) dut (.*);
    always #1 clk = !clk;
    reg [9:0] expected [0:23];
    task automatic ticks(input integer n);
        repeat (n) @(negedge clk);
    endtask
    initial begin
        $readmemh("expected.mem", expected);
        for (int mode = 0; mode < 2; mode++) begin
            int length, offset;
            length = mode == 0 ? 16 : 8;
            offset = mode == 0 ? 0 : 16;
            trace_switch = mode != 0;
            reset_button = 1; ticks(12); reset_button = 0; ticks(12);
            if (dut.count != 0 || dut.misses != 0 || led[5]) $fatal;
            for (int n = 0; n < length; n++) begin
                step_button = 1; ticks(1); step_button = 0; ticks(8);
                if (int'(dut.count) != n) $fatal;
                step_button = 1; ticks(16); step_button = 0; ticks(12);
                if ({dut.misses, led[4:3], led[0], led[1], led[2]} !== expected[offset+n]
                    || int'(dut.count) != n+1 || led[5] != (n+1 == length))
                    $fatal(1, "Trace %0d mismatch at branch %0d", mode, n+1);
            end
            step_button = 1; ticks(16); step_button = 0; ticks(12);
            if (int'(dut.count) != length || int'(dut.misses) != (mode == 0 ? 10 : 2)) $fatal;
            $display("PASS trace %0d: %0d branches, %0d misses", mode, dut.count, dut.misses);
        end
        $finish;
    end
endmodule
