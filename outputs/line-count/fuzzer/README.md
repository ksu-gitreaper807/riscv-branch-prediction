# EDGE 50T processor and input fuzzer

Run `bash dry-run.sh` from this directory with Verilator 5, GHDL, Python 3, a C++ toolchain and the Chipyard GCC tools. Set RISCV_BIN to the directory containing riscv64-unknown-elf-gcc and objcopy if needed. The bundled firmware.mem is ready for Vivado. Both builds of filter.S must keep the first byte load at PC 16 and the result store at PC 36 (original) or 40 (edited) for the timing markers.

For Vivado, run `vivado -mode batch -source build.tcl` here. Check utilization.rpt and timing.rpt. Program the resulting edge_fuzzer.bit with `openFPGALoader -c ft2232 edge_fuzzer.bit`. Open the second USB serial channel at 115200 8N1, then press and release SW22 to repeat. The design runs automatically on configuration. K3 lights on success. The LCD shows original and edited misses in decimal and cycles in hex. UART P is the 32-bit pattern, M the two miss counts, C the two cycle counts, all hexadecimal. CHECK FAILED indicates timeout, an incorrect count or an unexpected branch total.

The CPU is derived from https://github.com/litex-hub/pythondata-cpu-vexriscv/blob/master/pythondata_cpu_vexriscv/verilog/VexRiscv_Full.v (generator hashes in the file header, MIT license included). Local changes expose the execute signals and use a 64-entry one-bit predictor instead of the stock static decode heuristic. Each candidate starts with a reset. The hardware clock counts from execution of the first sample load to execution of the result store, including pipeline stalls. The paired firmware images share the same instruction addresses.

Each 32-bit pattern supplies a text block, least significant bit first. A zero bit yields a newline, a one bit yields A. The checker compares both counts to GNU wc -l.
