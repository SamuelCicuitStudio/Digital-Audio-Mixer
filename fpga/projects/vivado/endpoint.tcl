# SPDX-License-Identifier: MIT
# Run from an empty scratch directory. Rebuild when Vivado or settings change.
set_param general.maxThreads 1
set_param synth.maxThreads 1
create_project -in_memory -part xc7a200tfbg484-2
create_ip -name xdma -vendor xilinx.com -library ip -version 4.2 -module_name betty_xdma -dir [pwd]
set ip [get_ips betty_xdma]
set config {
    mode_selection Advanced
    pl_link_cap_max_link_width X1
    pl_link_cap_max_link_speed 5.0_GT/s
    axi_data_width 64_bit
    axisten_freq 125
    xdma_axi_intf_mm AXI_Stream
    xdma_rnum_chnl 1
    xdma_wnum_chnl 1
    axilite_master_en true
    cfg_mgmt_if true
}
set props {}
foreach {key value} $config {lappend props CONFIG.$key $value}
set_property -dict $props $ip
report_property -file endpoint_properties.rpt $ip
foreach {key value} $config {
    set got [get_property CONFIG.$key $ip]
    if {$got ne $value && !([string is boolean -strict $value] && [string is boolean -strict $got] && !!$got == !!$value)} {
        error "Expected $key=$value, got $got"
    }
}
generate_target all $ip
synth_ip $ip
puts "PASS XDMA Gen2 x1 endpoint synthesis"
