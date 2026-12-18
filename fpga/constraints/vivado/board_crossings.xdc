# SPDX-License-Identifier: MIT
# Separate external sources, no assumed edge relationship. Only these four
# directions exist. Bound transfer delay even for FIFO payload storage.
# See AMD UG903, Constraining Asynchronous Signals.
set_max_delay -datapath_only 7.000 -from [get_clocks core_clk] -to [get_clocks converter_clk]
set_max_delay -datapath_only 7.000 -from [get_clocks converter_clk] -to [get_clocks core_clk]
set_max_delay -datapath_only 7.000 -from [get_clocks core_clk] -to [get_clocks peer_clk]
set_max_delay -datapath_only 7.000 -from [get_clocks peer_clk] -to [get_clocks core_clk]
# The Gray MSB and binary MSB are identical. Synthesis can share that flop.
# 4 ns is half the fastest pointer update interval. Only stage one crosses.
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/converters/to_core/r(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/converters/to_core/r1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/converters/to_core/w(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/converters/to_core/w1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/converters/to_peer/r(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/converters/to_peer/r1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/converters/to_peer/w(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/converters/to_peer/w1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/controller/to_core/r(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/controller/to_core/r1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/controller/to_core/w(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/controller/to_core/w1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/controller/to_peer/r(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/controller/to_peer/r1_reg\[[0-3]\]}]
set_bus_skew 4.000 -from [get_cells -hierarchical -regexp {engine/controller/to_peer/w(gray_reg\[[0-3]\]|p_reg\[3\])}] -to [get_cells -hierarchical -regexp {engine/controller/to_peer/w1_reg\[[0-3]\]}]
