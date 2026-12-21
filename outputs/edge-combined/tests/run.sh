#!/usr/bin/env bash
set -eu
export PATH="$HOME/Desktop/chipyard/.conda-env/bin:$PATH"
cd "$(dirname "$0")/.."
root=$PWD
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
ghdl --synth --out=verilog uart_link.vhd lcd_16x2.vhd board_io.vhd -e board_io > "$out/io.v"
verilator --cc --exe --build -j 3 -Wno-fatal --top-module edge_combined \
    -GDEBOUNCE=4 -GAUTO_TICKS=250000 --Mdir "$out/obj" "$out/io.v" \
    rocket/table_512x1.sv rocket/BTB.sv rocket_replay.sv edge_rocket.sv VexRiscv.v engine.sv edge_fuzzer.sv edge_combined.sv "$root/tests/board.cpp"
PYTHONDONTWRITEBYTECODE=1 python3 tests/check.py "$out/obj/Vedge_combined"
