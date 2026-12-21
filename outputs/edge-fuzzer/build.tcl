cd [file dirname [file normalize [info script]]]
create_project -in_memory -part xc7a50tftg256-1
read_verilog VexRiscv.v
read_verilog -sv {engine.sv edge_fuzzer.sv}
read_vhdl {uart_link.vhd lcd_16x2.vhd board_io.vhd}
read_xdc edge.xdc
synth_design -top edge_fuzzer -part xc7a50tftg256-1
opt_design
place_design
route_design
report_utilization -file utilization.rpt
report_timing_summary -file timing.rpt
foreach delay {min max} {
    set path [get_timing_paths -delay_type $delay -max_paths 1]
    if {![llength $path] || [get_property SLACK $path] < 0} {error "Check $delay timing"}
}
write_bitstream -force edge_fuzzer.bit
