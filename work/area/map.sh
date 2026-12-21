set -eu
area="$PWD/work/area"
export PATH="$area/usr/bin:$PATH"
export LD_LIBRARY_PATH="$area/usr/lib"
cd "outputs/$1"
yosys -p "read_verilog -sv $area/io.v rocket/*.sv rocket_replay.sv edge_rocket.sv $3; synth_xilinx -family xc7 -top $2 -flatten -run :map_luts; opt_expr -mux_undef -noclkinv; abc -exe $area/usr/bin/abc -luts 2:2,3,6:5,10,20; clean; techmap -map +/xilinx/ff_map.v; xilinx_srl -fixed -minlen 3; techmap -map +/xilinx/lut_map.v -map +/xilinx/cells_map.v -D LUT_WIDTH=6; xilinx_dffopt; opt_lut_ins -tech xilinx; synth_xilinx -family xc7 -run finalize:; tee -o $area/$2.json stat -json" > "$area/$2.log" 2>&1
