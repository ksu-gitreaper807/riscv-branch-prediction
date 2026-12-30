set directory [file dirname [file normalize [info script]]]
set bitfile [file join $directory edge_combined_three_pages.bit]
if {![file exists $bitfile]} { error "The EDGE demo bitstream is missing." }
open_hw_manager
connect_hw_server
set targets [get_hw_targets -quiet]
if {[llength $targets] != 1} { error "Connect one EDGE Artix-7 JTAG target." }
current_hw_target [lindex $targets 0]
open_hw_target
set devices [get_hw_devices -quiet -filter {PART == xc7a50t}]
if {[llength $devices] != 1} { error "Expected one XC7A50T target." }
set dev [lindex $devices 0]
current_hw_device $dev
set_property PROGRAM.FILE $bitfile $dev
program_hw_devices $dev
refresh_hw_device -update_hw_probes false $dev
puts "EDGE_PROGRAM_OK $dev"
close_hw_target
exit
