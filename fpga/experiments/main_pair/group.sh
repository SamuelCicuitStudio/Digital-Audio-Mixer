#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
src=$PWD/experiments/main_pair
work=$PWD/build/group-main
mkdir -p "$work"
files=("$PWD/rtl/dsp/arithmetic/round_sat.v" "$src/group_sum.v")
cd "$work"
python3 "$src/group.py" frames.txt
iverilog -g2001 -Wall -s tb_group_sum -o sum "${files[@]}" "$src/tb_group_sum.v"
vvp ./sum >icarus.log
grep '^PASS 1008 ' icarus.log
mv sums.txt icarus.txt
verilator -Wno-fatal --binary --timing --language 1364-2001 --top-module tb_group_sum -j 2 "${files[@]}" "$src/tb_group_sum.v" >compile.log 2>lint.log
obj_dir/Vtb_group_sum >verilator.log
grep '^PASS 1008 ' verilator.log
cmp sums.txt icarus.txt
yosys -ql synth.log -p "read_verilog ${files[*]}; synth_xilinx -family xc7 -top group_sum -noiopad -noclkbuf -flatten; check -assert; write_json sum.json"
{ iverilog -V 2>/dev/null | sed -n '1p'; verilator --version; yosys -V; } >versions.txt
python3 "$src/group.py" frames.txt group-main.json
