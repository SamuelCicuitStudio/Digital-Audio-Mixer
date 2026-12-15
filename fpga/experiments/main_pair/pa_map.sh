#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Isolated, unconstrained logic count only. Never reads an ISE project.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$1
test -s "$out/trial_top.v"
rtl="$(xargs <"$out/keep.f") $out/trial_top.v"
sha256sum $rtl "$out/keep.f" experiments/main_pair/pa_map.sh >"$out/map.inputs"
yosys -V >"$out/map.version"
yosys -ql "$out/hier.log" -p "read_verilog -defer $rtl; hierarchy -check -top betty_system; proc; opt; check -assert; stat; write_json $out/hier.json"
yosys -ql "$out/map.log" -p "read_verilog -defer $rtl; synth_xilinx -family xc7 -top betty_system -noiopad -noclkbuf; tee -o $out/xc7.json stat -json"
sha256sum -c --quiet "$out/map.inputs"
