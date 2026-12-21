module board_test;
    bit clk, reset_button;
    always #5 clk = !clk;
    wire ready_led, usb_uart_txd, lcd_rs, lcd_e;
    wire [7:0] lcd_data;
    edge_fuzzer dut(.*);
    reg [7:0] value;
    integer i, j;
    initial begin
        repeat (32) begin
            @(negedge usb_uart_txd);
            repeat (651) @(posedge clk);
            for (i=0;i<8;i=i+1) begin
                value[i]=usb_uart_txd;
                repeat (434) @(posedge clk);
            end
            if (!usb_uart_txd) $fatal(1,"UART stop bit");
            $write("%c",value);
        end
        if (!ready_led) $fatal(1,"No result");
        $display("LCD %s",dut.display_text);
        $finish;
    end
    initial begin
        repeat (2000000) @(posedge clk);
        $fatal(1,"Board timeout");
    end
endmodule
