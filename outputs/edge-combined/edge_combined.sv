module edge_combined #(
    parameter integer DEBOUNCE = 500000,
    parameter integer AUTO_TICKS = 25000000
)(
    input wire clk, page_button, step_button, reset_button, phase_button, trace_switch, auto_switch,
    input wire mode_switch, usb_uart_rxd,
    output wire usb_uart_txd, ready_led,
    output wire [5:0] led,
    output wire [3:0] digit,
    output wire [6:0] seg,
    output wire dp, lcd_rs, lcd_e,
    output wire [7:0] lcd_data
);
    // Both engines use the same 50 MHz clock. Accept SW5 after 10 ms stable.
    (* ASYNC_REG = "TRUE" *) reg [1:0] synced = 0;
    (* ASYNC_REG = "TRUE" *) reg [1:0] reset_sync = 0;
    reg reset_held = 0;
    integer reset_count = 0;
    reg fuzz = 0;
    integer stable = 0;
    always @(posedge clk) begin
        synced <= {synced[0],mode_switch};
        reset_sync <= {reset_sync[0],reset_button};
        if (reset_sync[1] == reset_held) reset_count <= 0;
        else if (reset_count == DEBOUNCE-1) begin
            reset_count <= 0;
            reset_held <= reset_sync[1];
        end else reset_count <= reset_count + 1;
        if (synced[1] == fuzz) stable <= 0;
        else if (stable == DEBOUNCE-1) begin
            fuzz <= synced[1];
            stable <= 0;
        end else stable <= stable + 1;
    end

    wire [255:0] trace_screen, fuzz_screen;
    wire [7:0] trace_byte, fuzz_byte, rx_byte;
    wire busy, received, trace_send, fuzz_send;
    wire [2:0] trace_led;
    wire [3:0] trace_digit;
    wire [6:0] trace_seg;
    wire trace_dp;

    // Ten consecutive F1 bytes cannot occur in any normal replay response.
    // Finish the UART byte already in flight, then send the reset marker.
    reg [3:0] reset_bytes = 0;
    reg reset_send = 0;
    wire reset_press = reset_sync[1] && !reset_held && reset_count == DEBOUNCE-1;
    wire notify_reset = reset_bytes != 0 || reset_send;
    always @(posedge clk) begin
        reset_send <= 0;
        if (fuzz) reset_bytes <= 0;
        else if (reset_press) reset_bytes <= 4'd10;
        else if (reset_bytes != 0 && !busy && !reset_send) begin
            reset_bytes <= reset_bytes - 1'b1;
            reset_send <= 1;
        end
    end

    edge_rocket #(.DEBOUNCE(DEBOUNCE), .AUTO_TICKS(AUTO_TICKS)) replay(
        .clk(clk), .page_button(page_button && !fuzz), .step_button(step_button && !fuzz),
        .phase_button(phase_button && !fuzz),
        .reset_button(reset_held || notify_reset || fuzz),
        .trace_switch(trace_switch), .auto_switch(auto_switch && !fuzz),
        .rx_valid(received && !fuzz), .rx_byte(rx_byte), .tx_busy(busy),
        .tx_start(trace_send), .tx_byte(trace_byte), .picture(trace_screen),
        .led(trace_led), .digit(trace_digit),
        .seg(trace_seg), .dp(trace_dp)
    );
    edge_fuzzer campaign(
        .clk(clk), .reset_button(reset_button || !fuzz), .busy(busy),
        .ready_led(), .fault(), .send(fuzz_send),
        .tx_byte(fuzz_byte), .display_text(fuzz_screen)
    );
    board_io io(
        .clk(clk), .rx(fuzz ? 1'b1 : usb_uart_rxd),
        .send(fuzz ? fuzz_send : notify_reset ? reset_send : trace_send),
        .tx_byte(fuzz ? fuzz_byte : notify_reset ? 8'hF1 : trace_byte),
        .picture(fuzz ? fuzz_screen : trace_screen), .tx(usb_uart_txd),
        .busy(busy), .received(received), .rx_byte(rx_byte),
        .lcd_rs(lcd_rs), .lcd_e(lcd_e), .lcd_data(lcd_data)
    );
    assign ready_led = 1'b0;
    assign led = {3'b000, fuzz ? 3'b000 : trace_led};
    assign digit = fuzz ? 4'b0000 : trace_digit;
    assign seg = fuzz ? 7'b1111111 : trace_seg;
    assign dp = fuzz || trace_dp;
endmodule
