module edge_fuzzer(
    input wire clk, reset_button,
    output wire ready_led, usb_uart_txd, lcd_rs, lcd_e,
    output wire [7:0] lcd_data
);
    reg [3:0] startup = 4'hf;
    always @(posedge clk) startup <= {startup[2:0],reset_button};
    wire reset = startup[3];
    wire done, fault;
    wire [7:0] original, edited;
    wire [15:0] old_cycles, new_cycles;
    wire [31:0] winner;
    engine search(.clk(clk), .reset(reset), .done(done), .fault(fault),
        .best_pattern(winner), .best_misses(original), .edited_misses(edited),
        .best_cycles(old_cycles), .edited_cycles(new_cycles));
    assign ready_led = done && !fault;

    function automatic [7:0] digit(input [3:0] n);
        digit = n < 10 ? 8'h30 + {4'b0,n} : 8'h37 + {4'b0,n};
    endfunction
    function automatic [31:0] hex4(input [15:0] x);
        hex4 = {digit(x[15:12]),digit(x[11:8]),digit(x[7:4]),digit(x[3:0])};
    endfunction
    function automatic [15:0] decimal2(input [7:0] x);
        decimal2 = {8'd48 + x/8'd10,8'd48 + x%8'd10};
    endfunction
    wire [255:0] display_text = fault ? "CHECK FAILED    PRESS RESET     " :
        !done ? "VEXRISCV RUNNINGFUZZ 128 PAIRS  " :
        {"MISSES ",decimal2(original)," -> ",decimal2(edited)," ",
         "CYC ",hex4(old_cycles)," > ",hex4(new_cycles),"h"};
    // One ASCII summary per campaign. All UART values are hexadecimal.
    wire [255:0] message = {"P=",hex4(winner[31:16]),hex4(winner[15:0]),
        " M=",digit(original[7:4]),digit(original[3:0]),"/",digit(edited[7:4]),digit(edited[3:0]),
        " C=",hex4(old_cycles),"/",hex4(new_cycles),8'h0d,8'h0a};
    reg [5:0] pos;
    wire busy;
    wire send = ready_led && !busy && pos < 32 && !reset;
    always @(posedge clk) begin
        if (reset) pos <= 0;
        else if (send) pos <= pos + 1'b1;
    end
    board_io io(.clk(clk), .rx(1'b1), .send(send), .tx_byte(message[255-pos[4:0]*8 -: 8]),
        .picture(display_text), .tx(usb_uart_txd), .busy(busy),
        .lcd_rs(lcd_rs), .lcd_e(lcd_e), .lcd_data(lcd_data));
endmodule
