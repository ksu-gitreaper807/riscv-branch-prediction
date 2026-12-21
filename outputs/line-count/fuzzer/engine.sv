module engine(
    input wire clk, reset,
    output reg done, fault,
    output reg [7:0] trial,
    output reg [31:0] best_pattern, pattern,
    output reg [7:0] best_misses, edited_misses,
    output reg [15:0] best_cycles, edited_cycles,
    output reg masked,
    output reg [7:0] misses, branches,
    output reg [15:0] cycles,
    output wire complete,
    output wire [31:0] result
);
    reg [31:0] rom [0:127];
    initial $readmemh("firmware.mem", rom);
    reg [31:0] rng;
    reg [4:0] hold_reset;
    reg [15:0] watchdog;
    reg measuring, save_pair;
    wire cpu_reset = reset || done || fault || hold_reset != 0;
    wire [29:0] ia, da;
    wire icyc, istb, dcyc, dstb, we, valid, prediction, taken, fire;
    wire [31:0] pc;
    wire read_i = icyc && istb;
    wire access_d = dcyc && dstb;
    wire [31:0] sample = pattern[da[4:0]] ? 32'd65 : 32'd10;
    assign complete = !cpu_reset && access_d && we && da == 30'h20000040;
    VexRiscv cpu(
        .clk(clk), .reset(cpu_reset), .externalResetVector(0),
        .timerInterrupt(1'b0), .softwareInterrupt(1'b0), .externalInterruptArray(0),
        .iBusWishbone_CYC(icyc), .iBusWishbone_STB(istb), .iBusWishbone_ADR(ia),
        .iBusWishbone_ACK(read_i), .iBusWishbone_DAT_MISO(rom[{masked,ia[5:0]}]),
        .iBusWishbone_ERR(1'b0), .dBusWishbone_CYC(dcyc), .dBusWishbone_STB(dstb),
        .dBusWishbone_WE(we), .dBusWishbone_ADR(da), .dBusWishbone_ACK(access_d),
        .dBusWishbone_DAT_MISO(sample), .dBusWishbone_DAT_MOSI(result),
        .dBusWishbone_ERR(1'b0), .branch_valid(valid), .branch_pred(prediction),
        .branch_taken(taken), .exec_pc(pc), .exec_fire(fire)
    );

    // Store only the highest-scoring original and its paired rewrite.
    // A set bit supplies a letter A. Explore fresh seeds every fourth trial.
    wire [31:0] mutation = 32'b1 << rng[4:0];
    wire [31:0] next_rng = {rng[30:0],rng[31]^rng[21]^rng[1]^rng[0]};
    reg [5:0] line_count;
    integer i;
    always @* begin
        line_count = 0;
        for (i=0; i<32; i=i+1)
            line_count = line_count + {5'b0,!pattern[i]};
    end
    always @(posedge clk) begin
        if (reset) begin
            done <= 0;
            fault <= 0;
            trial <= 0;
            pattern <= 0;
            rng <= 32'h6145b93e;
            best_pattern <= 0;
            best_misses <= 0;
            edited_misses <= 0;
            best_cycles <= 0;
            edited_cycles <= 0;
            masked <= 0;
            save_pair <= 0;
            hold_reset <= 12;
        end else if (!done && !fault) begin
            if (hold_reset != 0) begin
                hold_reset <= hold_reset - 1'b1;
                measuring <= 0;
                cycles <= 0;
                misses <= 0;
                branches <= 0;
                watchdog <= 0;
            end else begin
                watchdog <= watchdog + 1'b1;
                if (&watchdog) fault <= 1;
                // Time from first byte load through the result store in execute.
                if (fire && pc == 16) measuring <= 1;
                if (measuring) cycles <= cycles + 1'b1;
                if (fire && pc == (masked ? 40 : 36)) measuring <= 0;
                if (valid && measuring) begin
                    branches <= branches + 1'b1;
                    if (prediction != taken) misses <= misses + 1'b1;
                end
                if (complete) begin
                    hold_reset <= 12;
                    masked <= !masked;
                    if (result != {26'b0,line_count} || branches != (masked ? 32 : 64))
                        fault <= 1;
                    if (!masked) begin
                        save_pair <= misses > best_misses;
                        if (misses > best_misses) begin
                            best_pattern <= pattern;
                            best_misses <= misses;
                            best_cycles <= cycles;
                        end
                    end else begin
                        if (save_pair) begin
                            edited_misses <= misses;
                            edited_cycles <= cycles;
                        end
                        rng <= next_rng;
                        if (trial == 127) done <= 1;
                        else begin
                            trial <= trial + 1'b1;
                            case (trial)
                                0: pattern <= 32'hffffffff;
                                1: pattern <= 32'hffff0000;
                                2: pattern <= 32'h33333333;
                                default: pattern <= trial[1:0] == 3 ? rng : best_pattern ^ mutation;
                            endcase
                        end
                    end
                end
            end
        end
    end
endmodule
