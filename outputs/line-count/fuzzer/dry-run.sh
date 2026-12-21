#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/Desktop/chipyard/.conda-env/bin:$PATH"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 firmware.py
ghdl --synth --out=verilog uart_link.vhd lcd_16x2.vhd board_io.vhd -e board_io > "$work/io.v"
for top in test board_test; do
    verilator --binary --timing -j 4 -Wno-fatal --top-module "$top" --Mdir "$work/$top" \
        VexRiscv.v engine.sv edge_fuzzer.sv "$work/io.v" "$top.sv"
    "$work/$top/V$top" > "$work/$top.log"
done
python3 verify.py "$work"
