#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Logic-level portability check. Keep memories abstract. No process kit used.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out"
yosys -V >"$out/version"
rtl=$(find rtl -name '*.v' |sort |xargs)
sha256sum $rtl >"$out/sources"
for module in sample_gain stream_biquad linked_dynamics bus_mac route_table link_rx; do
    echo "$module"
    yosys -ql "$out/$module.log" -p "read_verilog -defer $rtl; hierarchy -check -top $module; proc; flatten; opt; wreduce; opt; memory -nomap; opt; check -assert; tee -o $out/$module.coarse.json stat -json; techmap; opt; abc -fast -g simple; opt_clean; check -assert; tee -o $out/$module.logic.json stat -json; write_json $out/$module.json"
done
sha256sum -c --quiet "$out/sources"
