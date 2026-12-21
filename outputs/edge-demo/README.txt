Rocket trace replay on the EDGE Artix-7

This demo replays the two saved Rocket loop traces. The FPGA computes each
prediction using 64 two-bit counters initialized to weakly not taken at reset.
traces.mem contains only the table index and actual outcome. expected.mem
contains the independent software results and is used only by the testbench.

Build on a machine with Vivado and Artix-7 device support. From this directory
run the command below, replacing 35 with 50 or 100 if indicated by the chip.
The intended parts are XC7A35T, XC7A50T and XC7A100T, package FTG256, speed -1.

  vivado -mode batch -source build.tcl -tclargs 35

Review the generated timing report for the 50 MHz clock. Connect the board's
programming USB port, open Vivado Hardware Manager, select Open Target > Auto
Connect, then Program Device with the generated edge-demo-<part>.bit file.

Set SW3 low for the original trace. Press and release the centre button (SW22)
to reset and latch that selection. Press and release the top button (SW21) once
per branch. D3 shows predicted taken, D4 actual taken, D5 a miss, D6 and D8 the
updated two-bit state (D6 is the low bit). D9 lights at the end of a trace.
The two rightmost decimal digits show cumulative misses. Expect 10 after 16
steps. Set SW3 high, reset, then expect 02 after 8 steps. Reset clears history.

To repeat the desktop test with Verilator and a C++ compiler on PATH:
  verilator --binary --timing --top-module testbench edge_demo.sv testbench.sv
  ./obj_dir/Vtestbench

The desktop test compares every direction, prediction, counter update and
running miss count. It also checks reset, end of trace and button filtering
with a shortened debounce interval for simulation.

Vendor board pin reference
https://allaboutfpga.com/edge-artix-7-fpga-kit-xdc-pin-details/
