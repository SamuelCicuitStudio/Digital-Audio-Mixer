#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
src="$root/experiments/main_pair"
work="${1:-$root/build/main-pair}"
mkdir -p "$work"
mapfile -t rtl < <(grep '^rtl/dsp/' simulation/mono.f | grep -v meter_bank)
files=("${rtl[@]/#/$root/}" "$src/main_pair.v")
cd "$work"
iverilog -Wall -g2001 -s tb_main_pair -o probe "${files[@]}" "$src/tb_main_pair.v"
vvp ./probe >icarus.log
cat icarus.log
grep -q '^PASS ' icarus.log
mv pair.txt icarus.txt
verilator -Wno-fatal --binary --timing --language 1364-2001 --top-module tb_main_pair -j 2 "${files[@]}" "$src/tb_main_pair.v" >compile.log 2>lint.log
obj_dir/Vtb_main_pair >verilator.log
grep '^PASS ' verilator.log
cmp pair.txt icarus.txt
yosys -ql synth.log -p "read_verilog ${files[*]}; synth_xilinx -family xc7 -top main_pair -noiopad -noclkbuf -flatten; check -assert; write_json pair.json"
{ iverilog -V 2>/dev/null | sed -n '1p'; verilator --version; yosys -V; } >versions.txt
