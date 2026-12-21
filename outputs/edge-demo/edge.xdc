# Invent Logics EDGE Artix-7 FTG256. See vendor XDC link in README.txt.
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
foreach {port pin} {
    clk N11 step_button K13 reset_button M14 trace_switch L5
    led[0] J3 led[1] H3 led[2] J1 led[3] K1 led[4] L3 led[5] L2
    digit[0] F2 digit[1] E1 digit[2] G5 digit[3] G4
    seg[0] G2 seg[1] G1 seg[2] H5 seg[3] H4 seg[4] J5 seg[5] J4 seg[6] H2 dp H1
} {
    set_property -dict [list PACKAGE_PIN $pin IOSTANDARD LVCMOS33] [get_ports $port]
}
create_clock -name sys_clk -period 20 [get_ports clk]
