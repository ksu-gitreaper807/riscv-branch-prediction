module edge_demo #(parameter integer DEBOUNCE_BITS = 19) (
    input wire clk, step_button, reset_button, trace_switch,
    output wire [5:0] led,
    output wire [3:0] digit,
    output reg [6:0] seg,
    output wire dp
);
    (* ASYNC_REG = "TRUE" *) reg [2:0] meta = 0, synced = 0;
    always @(posedge clk) begin
        meta <= {reset_button, trace_switch, step_button};
        synced <= meta;
    end

    reg pressed = 0;
    reg [DEBOUNCE_BITS-1:0] stable_count = 0;
    wire step = (&stable_count) && synced[0] && !pressed;
    always @(posedge clk) begin
        if (synced[0] == pressed) stable_count <= 0;
        else if (&stable_count) begin
            pressed <= synced[0];
            stable_count <= 0;
        end else stable_count <= stable_count + 1'b1;
    end

    // Each record holds PC[7:2] and the observed direction.
    reg [6:0] trace_rom [0:23];
    initial $readmemh("traces.mem", trace_rom);
    reg optimized = 0;
    reg [4:0] count = 0, misses = 0;
    wire [4:0] length = optimized ? 8 : 16;
    wire done = count == length;
    wire [4:0] address = done ? 0 : (optimized ? 5'd16 : 5'd0) + count;
    wire [6:0] record = trace_rom[address];
    reg [1:0] counters [0:63];
    wire [1:0] current = counters[record[6:1]];
    wire actual = record[0];
    wire wrong = current[1] != actual;
    reg predicted_led = 0, actual_led = 0, miss_led = 0;
    reg [1:0] state_led = 1;
    integer i;
    always @(posedge clk) begin
        if (synced[2]) begin
            optimized <= synced[1];
            count <= 0;
            misses <= 0;
            predicted_led <= 0;
            actual_led <= 0;
            miss_led <= 0;
            state_led <= 1;
            for (i = 0; i < 64; i = i+1) counters[i] <= 2'd1;
        end else if (step && !done) begin : update_branch
            reg [1:0] trained;
            trained = current;
            if (actual && current != 3) trained = current + 1'b1;
            if (!actual && current != 0) trained = current - 1'b1;
            counters[record[6:1]] <= trained;
            state_led <= trained;
            predicted_led <= current[1];
            actual_led <= actual;
            miss_led <= wrong;
            if (wrong) misses <= misses + 1'b1;
            count <= count + 1'b1;
        end
    end
    assign led = {done, state_led, miss_led, actual_led, predicted_led};

    reg [15:0] scan = 0;
    always @(posedge clk) scan <= scan + 1'b1;
    wire tens = scan[15];
    wire [3:0] numeral = tens ? 4'(misses / 5'd10) : 4'(misses % 5'd10);
    assign digit = tens ? 4'b0100 : 4'b1000;
    assign dp = 1;
    always @* begin
        case (numeral) // active low, gfedcba
            0: seg = 7'h40; 1: seg = 7'h79; 2: seg = 7'h24;
            3: seg = 7'h30; 4: seg = 7'h19; 5: seg = 7'h12;
            6: seg = 7'h02; 7: seg = 7'h78; 8: seg = 7'h00;
            9: seg = 7'h10; default: seg = 7'h7f;
        endcase
    end
endmodule
