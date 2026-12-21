A zero-miss sensor filter
=========================
A sensor sends packets of exactly 16 unsigned bytes. Sum the readings from
128 through 254. A reading of 255 means the sensor disconnected: reject the
whole packet and return -1. The supplied Rocket executable checks the answer
after both its first and its second call to the same filter.

The demonstration has three independent measurements:
  Misses     The EDGE two-bit predictor's mistakes. With --port these come
             from the physical FPGA. Offline they come from its VHDL UART
             simulation. Each trace starts with a fresh predictor.
  Cold/Warm  Rocket cycles between the first filter instruction retiring
             and the first instruction after the region retiring, on the
             first invocation and on an immediate repeat in the same run.
             These are measured program cycles, independent of UART speed.
  Periodic   A software predictor trained only on a separate alternating
             packet, then frozen. It uses each branch PC and visit count.
             This column applies to the branching kernel only.

Run the demo
------------
Extract the ZIP. From the sensor-demo directory on the Arch laptop:

    python demo.py

This prints saved measurements without connecting to hardware. For a live
demo use the EDGE XC7A50T with the included edge_demo_50t.bit and
the USB PROG / UART connector. The design and pin assignments are unchanged.

    sudo pacman -S --needed python-pyserial
    python -m serial.tools.list_ports -v
    python demo.py --port /dev/ttyUSB1

Replace the port with the board's UART channel. Set SW4 HIGH for automatic
replay at two decisions per second. The default five trials take about 76
seconds of automatic steps plus connection and readback time. Each trial
resets predictor history, compares hardware totals with the tested RTL
reference, and writes a full measured JSON under board-reports/. Use
--output to choose a fresh directory for a later run.

For a button-by-button demonstration of the zero-miss case:

    python demo.py --case alternate-fixed --port /dev/ttyUSB1 --debug

Set SW4 LOW. When D10 lights, press and release SW21. Repeat 16 times.
Watch D9: it turns on when all checks finish. The miss display stays at 00.
D3/D4 show predicted/actual taken, and D5 indicates a miss. Run fault-fixed
the same way; press 8 causes a miss, the display reaches 01 and the
program's checked result is -1. The terminal distinguishes the result
measured by Rocket from the predictor's guesses. SW4 can be toggled live.

What to show, in order
----------------------
1. grouped-branching then alternate-branching: same 16 readings, same sum
   of 1451. The ordinary loop checks for a fault, checks the threshold, and
   checks whether to loop. Reordering samples changes threshold outcomes.
   The FPGA sees 5 misses on grouped input, 18 on alternating input.
2. alternate-masked: selecting the contribution with a bit mask removes
   the threshold branch; the repeating loop and fault check remain. Look
   at the Warm column to see whether fewer misses bought execution speed.
3. alternate-fixed: packet size is guaranteed to be 16, so the assembler
   emits 16 copies of the masked step. Each one still has a real conditional
   fault check. A valid packet falls through on all 16: 0 misses from reset.
4. fault-fixed: a 255 in slot 8 forces the error path. The predictor misses
   once and the filter rejects the packet. This is a positive control: the
   zero in the previous trial came from successful predictions of real checks.
5. For the trained predictor experiment use:
       python demo.py --case alternate-branching --case grouped-branching
   Training alternates low/high values. The alternating test has different
   values but the same pattern; the grouped test changes the pattern.
   Inspect the Periodic column. That predictor is evaluated on the laptop.

How the code works
------------------
The three kernels are in sensor.S. In ordinary C-like notation, one iteration
of the branching version does this:
    if (sample == 255) return -1;
    if (sample >= 128) sum += sample;

Both optimized versions preserve the fault check. For data values 0..255,
sample >> 7 is 0 or 1. Its negation gives an all-zero or all-one register, so
    sum += sample & -(sample >> 7);
adds precisely the qualifying values. The masked kernel keeps the loop.
The fixed kernel unrolls it. Use fixed-size unrolling only when the packet
length is guaranteed by the caller.

The grouped, alternating and mixed test packets are permutations of exactly
the same 16 values, including 127 and 128. The fault packet exercises early
exit. The sensor data are synthetic. The larger fixed kernel takes more
cycles on its first invocation here; cold and repeated-call timings are
reported together. The benchmark combines prediction, instruction count,
layout and cache behavior, so it does not isolate a cycle cost per miss.

Reproduce
---------
traces/ contains real Rocket retirements. results/measurements.json holds
all 13 checked cases. Each case was separately compiled with its packet and
expected result. The branching kernels retain the same filter PCs across
these fixtures. Each source hash covers sensor.S; each ELF hash also covers
the chosen fixture. The periodic predictor uses a separate training packet.
To regenerate on the original Linux Chipyard installation:

    python build_traces.py ~/Desktop/chipyard
    python verify_rtl.py
    python demo.py --all

verify_rtl.py uses GHDL and the VHDL from the existing board project. It
drives the serial receive pin, samples replies on the transmit pin, and
checks every returned two-bit counter transition against a software replay.
Keep the new physical JSON reports if you present the results as board data.
