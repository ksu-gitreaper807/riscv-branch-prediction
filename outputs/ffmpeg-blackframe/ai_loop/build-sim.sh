#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../../edge-rocket-lcd"
out=$(realpath -m "${1:?pass an absolute build directory}")
mkdir -p "$out"
ghdl --synth --out=verilog uart_link.vhd lcd_16x2.vhd board_io.vhd -e board_io > "$out/io.v"
verilator --cc --exe --build -j 3 -Wno-fatal --top-module edge_rocket \
  -GDEBOUNCE=4 -GAUTO_TICKS=250000 --Mdir "$out/obj" "$out/io.v" \
  rocket/table_512x1.sv rocket/BTB.sv rocket_replay.sv edge_rocket.sv "$PWD/tests/board.cpp"
