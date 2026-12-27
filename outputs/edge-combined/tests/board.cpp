// Drive only the board pins. Decode the LCD bus and USB UART transmitted by the DUT.
#include "Vedge_combined.h"
#include <array>
#include <cstdint>
#include <deque>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

struct Board {
    Vedge_combined dut;
    static constexpr int baud_ticks = 434;
    std::array<std::string,2> rows{std::string(16,' '),std::string(16,' ')};
    int addr = 0;
    int next_sample = 0, bit = 0;
    unsigned value = 0;
    std::deque<unsigned> reply;

    Board() {
        dut.clk=0; dut.usb_uart_rxd=1; dut.step_button=0; dut.page_button=0; dut.reset_button=0;
        dut.mode_switch=0; dut.trace_switch=0; dut.auto_switch=0; dut.phase_button=0; dut.eval();
    }
    void clocks(int n) {
        while (n-- > 0) {
            auto en = dut.lcd_e, tx = dut.usb_uart_txd;
            dut.clk=1; dut.eval(); dut.clk=0; dut.eval();
            if (en && !dut.lcd_e) {
                unsigned b = dut.lcd_data;
                if (dut.lcd_rs) {
                    if ((addr & 63) < 16) rows[(addr >> 6) & 1][addr & 63] = char(b);
                    ++addr;
                } else if (b & 128) addr = b & 127;
            }
            if (next_sample) {
                if (--next_sample == 0) {
                    if (bit < 8) {
                        value |= unsigned(dut.usb_uart_txd) << bit++;
                        next_sample = baud_ticks;
                    } else {
                        if (!dut.usb_uart_txd) throw std::runtime_error("UART stop bit");
                        reply.push_back(value);
                    }
                }
            } else if (tx && !dut.usb_uart_txd) {
                value = 0; bit = 0; next_sample = baud_ticks + baud_ticks/2;
            }
        }
    }
    void send(unsigned byte) {
        dut.usb_uart_rxd=0; clocks(baud_ticks);
        for (int i=0;i<8;++i) { dut.usb_uart_rxd=(byte>>i)&1; clocks(baud_ticks); }
        dut.usb_uart_rxd=1; clocks(baud_ticks);
    }
};
int main() {
    Board b;
    std::string line;
    while (std::getline(std::cin,line)) {
        std::istringstream in(line);
        std::string cmd; in >> cmd;
        int v=0;
        if (cmd=="tick") { in >> v; b.clocks(v); }
        else if (cmd=="mode") { in >> v; b.dut.mode_switch=v; b.clocks(20); }
        else if (cmd=="step") { in >> v; b.dut.step_button=v; b.clocks(20); }
        else if (cmd=="page") { in >> v; b.dut.page_button=v; b.clocks(20); }
        else if (cmd=="phase") { in >> v; b.dut.phase_button=v; b.clocks(20); }
        else if (cmd=="resetkey") { in >> v; b.dut.reset_button=v; b.clocks(20); }
        else if (cmd=="reset") {
            in >> v; b.dut.trace_switch=v; b.dut.reset_button=1; b.clocks(20);
            b.dut.reset_button=0; b.clocks(600);
        } else if (cmd=="trace") { in >> v; b.dut.trace_switch=v; b.clocks(4); }
        else if (cmd=="auto") { in >> v; b.dut.auto_switch=v; b.clocks(4); }
        else if (cmd=="write") { while(in >> std::hex >> v) b.send(v); }
        else if (cmd=="read") {
            in >> v; int timeout = 6000*(v+1);
            while (int(b.reply.size()) < v && timeout-- > 0) b.clocks(1);
            while (v-- > 0 && !b.reply.empty()) {
                std::cout << std::hex << b.reply.front() << " "; b.reply.pop_front();
            }
        } else if (cmd=="screen") {
            std::cout << b.rows[0] << "|" << b.rows[1];
        } else if (cmd=="pins") std::cout << std::dec << int(b.dut.led) << " " << int(b.dut.ready_led);
        else return 1;
        std::cout << "\n" << std::flush;
    }
}
