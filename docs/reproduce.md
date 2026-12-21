# Reproducing the study

Start in the root of an extracted copy. Use a disposable clone for experiments because some scripts regenerate tracked data. Paths below assume a Linux shell. No FPGA is needed for the first three steps.

## 1. Audit the stored results

    python3 poster/check.py
    python3 poster/charts.py

The first script rechecks the three Rocket summaries, the 128 one-bit predictor calculations, the fuzzer cycle totals and the sensor records. The second creates editable SVG files. Optional PNG export uses librsvg, for example `rsvg-convert -w 3200 poster/rocket.svg > poster/rocket.png`.

## 2. Run RTL simulation

Use GHDL with Verilog synthesis output, Verilator 5, a C++ compiler, make and Python 3. For the firmware build, set RISCV_BIN to the folder containing riscv64-unknown-elf-gcc and riscv64-unknown-elf-objcopy. The scripts default to the Chipyard toolchain beneath ~/Desktop/chipyard.

    bash outputs/edge-combined/tests/run.sh
    bash outputs/line-count/fuzzer/dry-run.sh

The first checks mode changes, serial responses and the LCD. Its brightness kernel is distinct from the paper's line-counting firmware. The second runs the paired newline programs and checks the received results against a reference. See [the fuzzer notes](../outputs/line-count/fuzzer/README.md).

## 3. Regenerate Rocket measurements

The capture script expects an existing Chipyard installation at ~/Desktop/chipyard with a built sims/verilator/simulator-chipyard.harness-RocketConfig, the RISC-V test linker script and the toolchain in .conda-env. See [capture.py](../outputs/ffmpeg-blackframe/capture.py) for paths and [run.py](../outputs/line-count/run.py) for the five input cases. The line counter reuses a harness from an earlier experiment.

    export PATH="$HOME/Desktop/chipyard/.conda-env/bin:$PATH"
    bash outputs/ffmpeg-blackframe/ai_loop/build-sim.sh "$PWD/work/reviewer-sim"
    (cd outputs/line-count && python3 run.py)

The recorded reports identify RocketConfig ece7b9ad. Different configurations can change both timings and predictions. Report the toolchain and configuration used for any new measurements.

## 4. Hardware

The [Rocket LCD handoff](../outputs/edge-rocket-lcd/handoff.md) covers the manual display and automatic replay. Match the exact EDGE XC7A50T-FTG256-1 board and pin constraints before programming. The two included bitstreams are the [earlier demo](../outputs/edge_demo_50t.bit) and the [Rocket replay LCD design](../outputs/edge_rocket_lcd.bit). Neither is a combined-mode bitstream. For the SW5 design see [its own build guide](../outputs/edge-combined/README.md). The files in work/area are exploratory Yosys estimates, separate from routed Vivado reports.

## Further material

- [Sensor demonstration](../outputs/sensor-demo/README.txt) and [countdown](../outputs/countdown/) include board records.
- [Rocket replay and input generator entry point](../outputs/run-demo.sh) runs two earlier demos.
- [Posterization](../outputs/posterize-demo/), [CRC](../outputs/crc-manifest/), [early predictor](../outputs/edge-vhdl/), [LCD](../outputs/edge-lcd/), [FFmpeg experiments](../outputs/ffmpeg-blackframe/) and [first Rocket dry run](../work/demo/) are background examples.
- For the paper, run pdflatex twice on the current .tex file in outputs with a full TeX Live installation including PGFPlots and the Times and Helvetica font packages. The PDF is already compiled.
