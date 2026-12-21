# Works from Vivado's Tcl Console or in batch mode.
set folder [file dirname [file normalize [info script]]]
set dest [file join $folder build]
file mkdir $dest
read_vhdl [file join $folder uart_link.vhd]
read_vhdl [file join $folder edge_demo.vhd]
read_xdc [file join $folder edge.xdc]
synth_design -top edge_demo -part xc7a50tftg256-1
opt_design
place_design
route_design
report_timing_summary -file [file join $dest timing.rpt]
report_utilization -file [file join $dest utilization.rpt]
write_bitstream -force [file join $dest edge_demo_50t.bit]
