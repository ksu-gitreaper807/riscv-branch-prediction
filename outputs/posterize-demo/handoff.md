# Four-shade camera preview on Rocket and EDGE

Open `comparison.png` to show the camera input and the four-shade output. The photo is a 36×48 grayscale thumbnail of the EDGE board used in the demo. Both RV64I programs take the same unsigned brightness bytes and write the same shade indices. The preview renders indices 0, 1, 2 and 3 as black, dark gray, light gray and white.

## Start with a pixel

At brightness 125, the correct shade is 1. At 128 it changes to 2. The baseline branches on whether the pixel is at least 128, then uses a comparison to select one of the two shades in that half. The rewrite uses the top two bits of the brightness byte. For example, binary `10000000` shifted right six places is `10`, shade 2. The loop branch remains. Both versions use the same load and output store per pixel.

## Run an 18-second board demonstration

1. Use the EDGE trace-replay firmware. To read the two rows on J7, use the LCD-enabled build. Set SW4 high for two decisions per second. Connect USB PROG / UART and find the serial port with `python -m serial.tools.list_ports -v`. The host needs Python and pyserial.
2. From the extracted `posterize-demo` directory, run each command and wait for the report. Replace the device name with the one on the lab PC.

   ```sh
   python host/replay.py /dev/ttyUSB1 results/strip-threshold.json before.json --debug
   python host/replay.py /dev/ttyUSB1 results/strip-shift.json after.json --debug
   ```

3. The first run processes 24 branches in about 12 seconds. The second processes 12 in about 6 seconds. These are display times. The simulated Rocket timings for these two kernels are 151 and 108 cycles on an immediate repeat. D10 indicates a pending branch. Flip SW4 low at any time and press SW21 once per pending event to read the prediction, outcome and training update.
4. For an audience question, pause during the baseline and ask what the predictor will do when the image crosses from a darker pixel into a lighter one. The 12 input brightnesses are 89, 93, 99, 103, 103, 128, 125, 138, 148, 163, 196 and 199. The data branch first sees five outcomes in the same direction. The sixth pixel is the first to cross 128. Stop before press 11, ask for a prediction, then step once. The LCD should show `I17 P:N A:T MISS` over `STATE 00>01 M:02`. The counter still predicts dark after this single bright pixel. In the optimized run the only remaining conditional is the loop backedge.
5. Compare the miss totals in your two saved JSONs. The reference strip results are 5 and 2. Show the full-photo comparison, then ask whether a program with exactly the same miss count can still run faster. The companion FFmpeg row-scheduling demo answers that question.

## Separate prediction from instruction count

The ramp and shuffled-ramp tests use the same threshold kernel and the same 256 brightness values. Only their order changes. The number of loop trips and upper-half decisions taken is identical. Both executed 2,176 instructions and 512 conditional branches. The ascending ramp took 2,704 repeat Rocket cycles and incurred four EDGE-model misses. The shuffled ramp took 3,072 cycles and incurred 134 model misses. The shuffle is a controlled experiment on the intensity ramp. The image conversion preserves the original photo's pixel order.

## Reproduce the measurement

The saved `results/measurements.json` compares first and immediate-repeat cycle counts, retired instructions, conditional branches, and software replay misses. The reference board model uses 64 two-bit counters initialized weakly not taken. `strip-*-rtl-report.json` records replay through the simulated UART pins. The `before.json` and `after.json` commands above produce physical board reports.

On the desktop with the existing Chipyard RocketConfig Verilator build:

```sh
python measure.py ~/Desktop/chipyard
```

Each program runs the pixel loop twice. After each pass Rocket compares every output byte with a separately generated three-threshold reference. Validation is outside the timed interval. The inputs are the photo, its central 12-pixel strip (a separate complete run for the board), and all 256 possible brightness values in ascending and seeded shuffled order. Cycle counts measure the interval between retirement of the first loop instruction and the first instruction after the loop. They include the effects of the whole instruction change. Image decoding, LCD updates and UART transfers are outside this interval. Both kernels are hand-written scalar RV64I. A compiler may already simplify a source-level threshold implementation.

