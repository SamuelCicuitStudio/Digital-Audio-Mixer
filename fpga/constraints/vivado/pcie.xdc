# SPDX-License-Identifier: MIT
# The GTP pairs are dedicated. Only the translated PERST# is SelectIO.
set_property -dict {PACKAGE_PIN A13 IOSTANDARD LVCMOS18} [get_ports PCIE_PERST_N]
set_property PACKAGE_PIN F6 [get_ports PCIE_REF_P]
set_property PACKAGE_PIN E6 [get_ports PCIE_REF_N]
set_property PACKAGE_PIN D7 [get_ports PCIE_TX_P]
set_property PACKAGE_PIN C7 [get_ports PCIE_TX_N]
set_property PACKAGE_PIN D9 [get_ports PCIE_RX_P]
set_property PACKAGE_PIN C9 [get_ports PCIE_RX_N]
create_clock -period 10.000 -name pcie_ref [get_ports PCIE_REF_P]
