#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# One compiler or simulator at a time. From the repository root, run
# bash fpga/scripts/live.sh after generating the system vectors.
set -euo pipefail
cd "$(dirname "$0")/.."
work=build/live
mkdir -p "$work"
flags=(-g2001 -Wall -DBETTY_LIVE -DBETTY_POWER_PREVIEW -DBETTY_AUX_PREVIEW)
iverilog "${flags[@]}" -s betty_c1_live -tnull -f projects/vivado/live.f
echo "PASS live_elaboration"
if [ "$#" = 0 ]; then set -- live room ring sai live_system live_c1 show cut live_aux live_fifo; fi
for name in "$@"; do
    echo "Building tb_$name"
    iverilog "${flags[@]}" -s "tb_$name" -o "$work/$name" -f projects/vivado/live.f "simulation/live/tb_$name.v" 2>"$work/$name.compile" || { cat "$work/$name.compile"; exit 1; }
    (cd build/vectors && vvp "../live/$name") | tee "$work/$name.log"
    if grep -Eq 'FAIL|ERROR:|FATAL:' "$work/$name.log"; then exit 1; fi
    grep -q "^PASS $name " "$work/$name.log"
done
