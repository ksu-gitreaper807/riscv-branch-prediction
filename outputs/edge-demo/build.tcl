# Run from the extracted demo directory.
if {$argc != 1 || [lindex $argv 0] ni {35 50 100}} {
    error "Supply 35, 50 or 100 to match the XC7A device on the board."
}
set part xc7a[lindex $argv 0]tftg256-1
read_verilog -sv edge_demo.sv
read_xdc edge.xdc
synth_design -top edge_demo -part $part
opt_design
place_design
route_design
report_timing_summary -file timing-$part.rpt
report_utilization -file utilization-$part.rpt
write_bitstream -force edge-demo-$part.bit
