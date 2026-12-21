module edge_rocket #(
    parameter integer DEBOUNCE = 500000,
    parameter integer AUTO_TICKS = 25000000
)(
    input wire clk, step_button, reset_button, trace_switch, auto_switch, usb_uart_rxd,
    output wire usb_uart_txd, ready_led,
    output wire [5:0] led,
    output wire [3:0] digit,
    output logic [6:0] seg,
    output wire dp, lcd_rs, lcd_e,
    output wire [7:0] lcd_data
);
    (* ASYNC_REG = "TRUE" *) logic [3:0] meta = 0, buttons = 0;
    logic held = 0;
    integer debounce_count = 0, auto_count = 0;
    always_ff @(posedge clk) begin
        meta <= {auto_switch,reset_button,trace_switch,step_button};
        buttons <= meta;
        if (buttons[0] == held) debounce_count <= 0;
        else if (debounce_count == DEBOUNCE-1) begin
            debounce_count <= 0;
            held <= buttons[0];
        end else debounce_count <= debounce_count + 1;
        if (!buttons[3] || buttons[2] || auto_count == AUTO_TICKS-1) auto_count <= 0;
        else auto_count <= auto_count + 1;
    end
    wire advance = buttons[3] ? auto_count == AUTO_TICKS-1 :
                                buttons[0] && !held && debounce_count == DEBOUNCE-1;

    logic powerup = 1;
    always_ff @(posedge clk) powerup <= 0;
    wire rx_valid, tx_busy;
    wire [7:0] rx_byte;
    logic tx_start = 0;
    logic [7:0] tx_byte;
    wire session_reset = rx_valid && rx_byte == 8'hA0;
    wire reset = powerup || buttons[2] || session_reset;

    logic live = 0, ended = 0, candidate = 0, pending = 0;
    logic [4:0] count = 0;
    logic [3:0] field = 0;
    logic [6:0] flags;
    logic [38:0] stream_pc, stream_target;
    wire finished = live ? ended : count == (candidate ? 8 : 16);
    wire parity_branch = !candidate && !count[0];
    wire [38:0] builtin_pc = candidate ? 39'h080000014 :
                             parity_branch ? 39'h08000000C : 39'h080000018;
    wire [38:0] fetch_pc = live ? stream_pc : builtin_pc;
    wire [38:0] target = live ? stream_target :
                         parity_branch ? 39'h080000014 : 39'h080000008;
    wire actual = live ? flags[0] :
                  candidate ? count != 7 : parity_branch ? !count[1] : count != 15;
    wire [1:0] kind = live ? flags[2:1] : 2'b00;
    wire ready, done;
    logic inflight = 0;
    typedef enum logic [2:0] {PREDICTION, METHODS, CONTEXT, TRAINER, RESULT, TARGET_CHECK} page_t;
    page_t page = RESULT;
    logic has_result = 0;
    wire issue = advance && ready && !inflight && !finished && (!live || pending) &&
                 (buttons[3] || !has_result || page == TARGET_CHECK);
    wire allow_resolution = buttons[3] || (advance && page == TRAINER);
    wire preview_ready, ras_target, target_matches;
    wire [8:0] idx;
    wire [7:0] history;
    wire predicted, btb_hit, target_valid;
    wire [38:0] predicted_target, trainer_address;
    wire trainer_valid, trainer_same, trainer_by_pc;
    rocket_replay engine(
        .clk(clk), .reset(reset), .start(issue), .allow_resolution(allow_resolution), .fetch_pc(fetch_pc), .target(target),
        .kind(kind), .upper_slot(live ? flags[3] : 1'b1), .actual(actual),
        .length_known(!live || flags[6]), .short_insn(live && flags[5]),
        .trainer_valid(trainer_valid), .trainer_same(trainer_same), .trainer_by_pc(trainer_by_pc),
        .trainer_address(trainer_address), .target_known(!live || flags[4]), .ready(ready), .done(done),
        .preview_ready(preview_ready), .ras_target(ras_target), .target_matches(target_matches),
        .history(history), .index_used(idx), .predicted(predicted),
        .btb_hit(btb_hit), .target_valid(target_valid), .predicted_target(predicted_target)
    );

    logic issued_actual, issued_slot, issued_known;
    logic [1:0] issued_kind;
    logic [38:0] issued_fetch;
    logic [7:0] step_number = 0;
    logic [3:0] misses_tens = 0, misses_ones = 0;
    logic [71:0] result_bytes;
    logic [3:0] bytes_left = 0;
    always_ff @(posedge clk) begin
        tx_start <= 0;
        if (reset) begin
            live <= session_reset && !buttons[2];
            candidate <= buttons[1];
            ended <= 0;
            field <= 0;
            pending <= 0;
            count <= 0;
            inflight <= 0;
            has_result <= 0;
            page <= RESULT;
            step_number <= 0;
            misses_tens <= 0;
            misses_ones <= 0;
            bytes_left <= 0;
            if (session_reset && !buttons[2]) begin tx_byte <= 8'hD0; tx_start <= 1; end
        end else begin
            if (live && rx_valid) begin
                if (rx_byte == 8'hA1 && !pending && !ended && !inflight) begin
                    field <= 1;
                    stream_pc <= 0;
                    stream_target <= 0;
                end else if (rx_byte == 8'hAF && !pending && !inflight && field == 0) begin
                    ended <= 1;
                    tx_byte <= 8'hDF;
                    tx_start <= 1;
                end else if (!rx_byte[7] && field != 0) begin
                    if (field == 1) flags <= rx_byte[6:0];
                    else if (field <= 7) stream_pc <= {stream_pc[31:0], rx_byte[6:0]};
                    else stream_target <= {stream_target[31:0], rx_byte[6:0]};
                    if (field == 13) begin
                        field <= 0;
                        pending <= 1;
                        tx_byte <= 8'hD1;
                        tx_start <= 1;
                    end else field <= field + 1'b1;
                end
            end
            if (issue) begin
                inflight <= 1;
                issued_actual <= actual;
                issued_fetch <= fetch_pc;
                issued_slot <= live ? flags[3] : 1'b1;
                issued_kind <= kind;
                issued_known <= !live || flags[4];
                step_number <= step_number + 1'b1;
                page <= PREDICTION;
                pending <= 0;
            end
            if (!buttons[3] && advance) begin
                if (preview_ready && page == PREDICTION) page <= METHODS;
                if (preview_ready && page == METHODS) page <= CONTEXT;
                if (preview_ready && page == CONTEXT) page <= TRAINER;
                if (!inflight && has_result && page == RESULT) page <= TARGET_CHECK;
                if (!inflight && finished && has_result && page == TARGET_CHECK) page <= RESULT;
            end
            if (done) begin
                inflight <= 0;
                has_result <= 1;
                page <= RESULT;
                if (predicted != issued_actual) begin
                    if (misses_ones == 9) begin
                        misses_ones <= 0;
                        misses_tens <= misses_tens == 9 ? 0 : misses_tens + 1'b1;
                    end else misses_ones <= misses_ones + 1'b1;
                end
                if (!live) count <= count + 1'b1;
                else begin
                    result_bytes <= {8'hD2, history, idx[7:0],
                        3'b0, target_valid, btb_hit, idx[8], predicted, issued_actual,
                        1'b0, target_valid ? predicted_target : 39'b0};
                    bytes_left <= 9;
                end
            end else if (bytes_left != 0 && !tx_busy && !tx_start) begin
                tx_byte <= result_bytes[71:64];
                result_bytes <= {result_bytes[63:0],8'b0};
                bytes_left <= bytes_left - 1'b1;
                tx_start <= 1;
            end
        end
    end

    function automatic [7:0] hex_digit(input logic [3:0] v);
        hex_digit = v < 10 ? 8'h30 + {4'b0,v} : 8'h37 + {4'b0,v};
    endfunction
    function automatic [79:0] address_hex(input logic [38:0] addr);
        address_hex[79:72] = hex_digit({1'b0,addr[38:36]});
        for (integer i=0; i<9; i=i+1)
            address_hex[i*8 +: 8] = hex_digit(addr[i*4 +: 4]);
    endfunction
    wire [23:0] index_hex = {hex_digit({3'b0,idx[8]}), hex_digit(idx[7:4]), hex_digit(idx[3:0])};
    wire [127:0] identity = {"#", hex_digit(step_number[7:4]), hex_digit(step_number[3:0]),
                             " ", address_hex(issued_fetch), ":", issued_slot ? "1" : "0"};
    logic [127:0] row1, row2;
    always_comb begin
        row1 = "ROCKET PREDICTOR";
        row2 = "PRESS SW21      ";
        if (preview_ready || (has_result && !inflight)) begin
            row1 = identity;
            case (page)
                PREDICTION: row2 = predicted ? "PRED: TAKEN     " : "PRED: NOT TAKEN ";
                METHODS: begin
                    case (issued_kind)
                        0: row1 = "DIR: BHT        ";
                        1: row1 = "DIR: JUMP TAKEN ";
                        2: row1 = "DIR: CALL TAKEN ";
                        3: row1 = "DIR: RET TAKEN  ";
                    endcase
                    row2 = !target_valid ? "TARGET: NONE    " :
                           ras_target ? "TARGET: RAS     " : "TARGET: BTB     ";
                end
                CONTEXT: begin
                    row1 = "H:00000000 I:000";
                    for (integer i=0; i<8; i=i+1)
                        row1[8*(13-i) +: 8] = history[7-i] ? "1" : "0";
                    row1[23:0] = index_hex;
                    row2 = btb_hit ? "BTB LOOKUP: HIT " : "BTB LOOKUP: MISS";
                end
                TRAINER: begin
                    if (issued_kind != 0) begin
                        row1 = "BHT TRAINER: N/A";
                        row2 = "UNCONDITIONAL   ";
                    end else if (!trainer_valid) begin
                        row1 = "NO PRIOR TRAINER";
                        row2 = {"I:", index_hex, " UNTRAINED "};
                    end else begin
                        row1 = {trainer_by_pc ? "LAST: " : "END:  ", address_hex(trainer_address)};
                        if (trainer_by_pc)
                            row2 = {"I:", index_hex, trainer_same ? " SAME      " : " DIFFERENT "};
                        else
                            row2 = {"I:", index_hex, trainer_same ? " SAME END  " : " DIFF END  "};
                    end
                end
                RESULT: row2 = {"P:", predicted ? "T" : "N", " A:", issued_actual ? "T" : "N",
                                predicted == issued_actual ? " HIT     " : " MISS    "};
                TARGET_CHECK: begin
                    if (!issued_actual) row2 = "FALL-THROUGH    ";
                    else if (!target_valid) row2 = "NO TARGET GUESS ";
                    else if (!issued_known) row2 = "TARGET UNCHECKED";
                    else row2 = target_matches ? "TARGET CORRECT  " : "TARGET WRONG    ";
                end
                default: row2 = "PRESS SW21      ";
            endcase
        end else if (finished) row2 = "TRACE EMPTY     ";
        else if (live && !pending) row2 = "WAITING FOR UART";
        else if (buttons[3]) row2 = "AUTO REPLAY     ";
    end

    board_io io(.clk(clk), .rx(usb_uart_rxd), .send(tx_start), .tx_byte(tx_byte),
        .picture({row1,row2}), .tx(usb_uart_txd), .busy(tx_busy), .received(rx_valid),
        .rx_byte(rx_byte), .lcd_rs(lcd_rs), .lcd_e(lcd_e), .lcd_data(lcd_data));

    logic [15:0] scan = 0;
    always_ff @(posedge clk) scan <= scan + 1'b1;
    assign dp = 1;
    assign digit = scan[15] ? 4'b0100 : 4'b1000;
    assign ready_led = live && pending && ready;
    wire result_visible = has_result && !inflight;
    assign led = {finished, live, result_visible,
                  result_visible && (predicted != issued_actual),
                  result_visible && issued_actual, result_visible && predicted};
    always_comb case (scan[15] ? misses_tens : misses_ones)
        0: seg=7'b1000000; 1: seg=7'b1111001; 2: seg=7'b0100100;
        3: seg=7'b0110000; 4: seg=7'b0011001; 5: seg=7'b0010010;
        6: seg=7'b0000010; 7: seg=7'b1111000; 8: seg=7'b0000000;
        default: seg=7'b0010000;
    endcase
endmodule
