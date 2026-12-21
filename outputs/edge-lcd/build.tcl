# Works from Vivado's Tcl Console or in batch mode.
set folder [file dirname [file normalize [info script]]]
set dest [file join $folder build]
file mkdir $dest
read_vhdl [file join $folder uart_link.vhd]
read_vhdl [file join $folder lcd_16x2.vhd]
read_vhdl [file join $folder edge_demo.vhd]
read_xdc [file join $folder edge.xdc]
synth_design -top edge_demo -part xc7a50tftg256-1
opt_design
place_design
route_design
report_timing_summary -file [file join $dest timing.rpt]
report_utilization -file [file join $dest utilization.rpt]
report_drc -file [file join $dest drc.rpt]
report_route_status -file [file join $dest route.rpt]
foreach delay_type {max min} {
    set path [get_timing_paths -quiet -delay_type $delay_type -max_paths 1]
    if {[llength $path] == 0} {error "Missing $delay_type timing path"}
    set slack [get_property SLACK $path]
    puts "EDGE timing $delay_type slack: $slack ns"
    if {$slack < 0} {error "Timing failed: $slack ns"}
}
write_bitstream -force [file join $dest edge_demo_50t_lcd.bit]
