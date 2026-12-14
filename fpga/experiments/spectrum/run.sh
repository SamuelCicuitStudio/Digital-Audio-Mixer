#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
src="$root/experiments/spectrum"
work="${1:-$root/build/selected-tap}"
mkdir -p "$work"
cd "$work"
work="$PWD"
files=("$root/rtl/dsp/analysis/meter_bank.v" "$src/selected_tap.v" "$src/tb_selected_tap.v")
iverilog -g2001 -Wall -s tb_selected_tap -o probe "${files[@]}"
verilator --binary --timing --language 1364-2001 -j 2 --top-module tb_selected_tap "${files[@]}" >compile.log
for tool in icarus verilator; do
    mkdir -p "$tool"
    (
        cd "$tool"
        cp ../tone.hex .
        if [[ "$tool" == icarus ]]; then vvp ../probe; else ../obj_dir/Vtb_selected_tap; fi >run.log
        grep '^PASS ' run.log
        if grep -E '^ERROR|^FAILED' run.log; then exit 1; fi
    )
done
cmp icarus/capture.txt verilator/capture.txt
yosys -ql synth.log -p "read_verilog $src/selected_tap.v; synth_xilinx -family xc7 -top selected_tap -noiopad -noclkbuf; check -assert; write_json tap.json"
{ iverilog -V 2>/dev/null | sed -n '1p'; verilator --version; yosys -V; } >versions.txt
echo "Matching traces in $work"
