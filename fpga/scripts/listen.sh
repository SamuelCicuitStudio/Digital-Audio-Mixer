#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eo pipefail
cd "$(dirname "$0")/../build/listen"
iverilog -g2001 -Wall -s tb_listen -o render \
    ../../rtl/dsp/arithmetic/round_sat.v ../../rtl/mixer/bus_mac.v \
    ../../rtl/routing/route_table.v ../../rtl/top/betty_fabric.v \
    ../../simulation/examples/tb_listen.v
vvp render | tee run.log
grep -q '^PASS listen ' run.log
