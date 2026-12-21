# EDGE 50T dual-mode demo

The top module edge_combined targets xc7a50tftg256-1 with the 50 MHz board oscillator. SW5 (M4) selects the active engine after 10 ms of stable input. Both engines share the LCD and UART. Switching abandons the current run and resets the inactive engine. Allow the LCD to refresh.

## Build at college

Extract the complete folder. Open a Vivado-enabled command prompt in edge-combined and run

    vivado -mode batch -source build.tcl

Keep firmware.mem beside build.tcl. The two programs are already assembled. The script checks post-route setup and hold slack before writing build/edge_combined.bit. Review build/utilization.rpt, timing.rpt, drc.rpt and route.rpt. Copy the new bitstream to the laptop and program once with

    openFPGALoader -c ft2232 build/edge_combined.bit

## SW5 down (0) — Rocket branch replay

SW3 selects the original or edited built-in trace at reset. Press SW22 to reset. SW4 low enables SW21 stepping through prediction, source, history, last trainer, outcome and target. SW4 high runs automatically at about two events per second. For laptop input set SW4 high and run with pyserial installed, replacing the serial device as needed.

    python3 replay.py /dev/ttyUSB1 examples/ffmpeg-original.json report.json --timeout 120

The 368-event replay takes about three minutes. The eight-event examples/candidate-trace.json is quicker. Stop the replay client before changing modes. A fresh client run resets the predictor. Returning to replay starts the built-in trace until the laptop sends a reset.

## SW5 up (1) — VexRiscv input fuzzing

Open the serial terminal at 115200 8N1 before switching. The campaign runs once on entry. Press SW22 to repeat. SW3 and SW4 have no effect here. The CPU runs both filter.S programs against each of 128 brightness patterns. The input generator mutates high-miss patterns. The LCD shows misses in decimal and cycles in hexadecimal for the highest-miss original and its paired edit. D10 marks completion. CHECK FAILED indicates a timeout or an incorrect result or branch count.

The expected UART line is P=AAD49B4D M=1B/02 C=018E/0150. All fields are hexadecimal. This means 27 versus 2 direction misses and 398 versus 336 cycles. This mode uses VexRiscv with a custom 64-entry last-outcome predictor. Replay uses Rocket predictor logic and a supplied trace. Compare scores within a mode.

## Offline test

Run bash tests/run.sh with GHDL, Verilator 5, Python 3 and a C++ compiler. The tests accelerate switch timing, decode LCD writes and sample UART at the board baud rate. The bitstream and physical measurements require Vivado and hardware.
