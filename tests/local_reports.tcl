# Run locally with quartus_sta -t after a successful Quartus 17.0 compile.
project_open NES
create_timing_netlist
read_sdc
file mkdir timing
set n 0
foreach_in_collection op [get_available_operating_conditions] {
    set_operating_conditions $op
    update_timing_netlist
    set f [open [file join timing corner-$n.txt] w]
    puts $f "model [get_operating_conditions_info $op -model]"
    puts $f "temperature [get_operating_conditions_info $op -temperature]"
    puts $f "voltage [get_operating_conditions_info $op -voltage]"
    foreach kind {setup hold} {
        puts $f "$kind clock-domain summaries (slack and TNS)"
        foreach row [get_clock_domain_info -$kind] { puts $f $row }
        report_timing -$kind -npaths 100 -detail full_path -file [file join timing $kind-$n.rpt]
    }
    close $f
    incr n
}
report_clocks -file timing/clocks.rpt
report_clock_transfers -setup -file timing/clock-transfers-setup.rpt
report_clock_transfers -hold -file timing/clock-transfers-hold.rpt
report_metastability -file timing/synchronizers.rpt
report_ucp -file timing/unconstrained.rpt
delete_timing_netlist
project_close
