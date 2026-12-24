# Windows FPGA demo

Install Python 3 and pyserial. Program the EDGE XC7A50T using Vivado and the bundled bitstream, then run START DEMO.cmd. Set FPGA_DEMO_PORT if Windows assigns a port other than COM6.

The bundled bitstream is the verified D3/D4/D5 build. SW21's three-page order is a source change in the combined design. Rebuild it with outputs/edge-combined/build.tcl to program that update. The runner's browser shows the three presentation tabs. The original UART page identifiers remain compatible.

The catalog pairs freshly compiled sensor Before and Codex After execution traces. Saved branch traces also include the earlier fully unrolled sensor demo and the line counter.
