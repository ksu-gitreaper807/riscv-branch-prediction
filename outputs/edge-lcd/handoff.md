# EDGE Artix-7 branch predictor on a 16×2 LCD

## Connect and build

1. Power off the EDGE board. Fit an HD44780-compatible 16×2 **parallel** character LCD to the 16-pin J7 connector. Match the module's pin 1 (VSS/GND) to J7 pin 1. If your module has an I²C backpack with only four exposed pins, this design needs access to the parallel pins.
2. Extract the project. From the extracted `edge-lcd` directory in a Vivado command prompt, run the following command. The target is `xc7a50tftg256-1`.

   ```sh
   vivado -mode batch -source build.tcl
   ```

3. Power the board and connect USB PROG / UART. In Vivado Hardware Manager choose **Open target → Auto connect → Program device** and select `build/edge_demo_50t_lcd.bit`. On the Arch laptop you can instead run the following commands from the extracted project after copying the generated file into its `build` directory.

   ```sh
   openFPGALoader -c ft2232 --detect
   openFPGALoader -c ft2232 build/edge_demo_50t_lcd.bit
   ```

The earlier `edge_demo_50t.bit` drives the LEDs and seven-segment display. Generate the LCD image with the Tcl script above. It checks timing after routing and writes reports to the build directory.

## Show one prediction at a time

Set SW3 low for the original trace and SW4 low for manual stepping. Press and release SW22 to reset. The LCD should show **BRANCH PREDICTOR** and **PRESS SW21**. Press and release SW21 once per branch.

| Press | First row | Second row | What happened |
|---|---|---|---|
| 1 | `I03 P:N A:T MISS` | `STATE 01>10 M:01` | Slot 03 predicted not taken. The taken outcome moves it to weakly taken. |
| 2 | `I06 P:N A:T MISS` | `STATE 01>10 M:02` | Slot 06 sees its first taken outcome. |
| 3 | `I03 P:T A:N MISS` | `STATE 10>01 M:03` | Slot 03 now predicts taken. The actual outcome moves it back to weakly not taken. |
| 4 | `I06 P:T A:T HIT` | `STATE 10>11 M:03` | Slot 06 correctly predicts taken. The miss count stays at three. |

**I** is the decimal predictor-table slot (00–63), **P** is predicted direction, **A** is actual direction, and **M** is cumulative misses modulo 100. The host report retains the full PC and miss total. The left state made this prediction. The right state will make the next prediction that uses this slot, unless another branch trains the slot first.

| Counter | Next prediction |
|---|---|
| 00 | Strongly not taken |
| 01 | Weakly not taken |
| 10 | Weakly taken |
| 11 | Strongly taken |

Flip SW4 high to advance twice per second. Flip it low to pause on a branch. The last result stays on screen after the trace ends, and D9 indicates completion. For the shorter trace, set SW3 high and press SW22. The original and shorter demos finish with 10 and 02 misses, respectively.

## Show a streamed trace

From the project directory on the computer connected to USB, use the existing replay tool. Replace the serial device with the board's UART port. Python needs pyserial.

```sh
python -m serial.tools.list_ports -v
python host/replay.py /dev/ttyUSB1 examples/trace.json report.json --debug --timeout 600
```

In manual mode D10 lights when a record is ready. Press SW21 once to train the predictor and display that result. After the first result, the LCD holds the most recent completed branch while waiting for more input. The host logs upload acknowledgements and saves the complete trace to JSON. A new host replay starts a fresh predictor history.

## Verify without the board

Run `python3 host/verify.py` with GHDL installed. The tests exercise the ROM in manual and automatic modes, the UART replies and host decoder, and the LCD's RS, E and eight data pins. The LCD bench checks the initialization commands, write timing, both rows, successive branches during refresh, and reset. Physical LCD operation and Vivado timing closure require the lab build.

J7 uses eight data wires with R/W grounded. The XDC maps RS to P5, E to T3, and DB0 through DB7 to T4, T2, R3, R1, R2, N4, M5 and P3, respectively. [Board manual](https://allaboutfpga.com/edge-artix-7-fpga-development-board-user-manual/) · [Board XDC](https://allaboutfpga.com/edge-artix-7-fpga-kit-xdc-pin-details/)
