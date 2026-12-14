#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# No vendor tools. Supply a fresh folder prepared by eq_fallback.py.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$1
test -s "$root/sources.json"
iverilog -V >"$root/iv.log" 2>&1
head -1 "$root/iv.log" >"$root/versions"
yosys -V >>"$root/versions"
python3 audit/eq_fallback.py synth "$root"
printf '%s\n' "$root"/b*_p*_n* | xargs -d '\n' -n 1 -P 3 python3 audit/eq_fallback.py simulate "$root"
python3 audit/eq_fallback.py report "$root" "$root/summary.json"
