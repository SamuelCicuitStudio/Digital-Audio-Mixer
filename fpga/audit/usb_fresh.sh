#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Check real queue backlog, partial serial frames, and clock pauses.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/usb_fresh.{v,sh} simulation/system.f $(cat "$out/files.f") >"$out/sources"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-fresh.XXXXXX")
echo "$obj" >"$out/obj"
verilator --version >"$out/version"
iverilog -V >"$out/iv-version" 2>&1
verilator --binary --timing --language 1364-2001 --top-module tb_usb_fresh -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/files.f" audit/usb_fresh.v >"$out/compile.log" 2>&1
for run in smoke sweep;do
    "$obj/Vtb_usb_fresh" +"$run" >"$out/$run.log"
    tail -3 "$out/$run.log"
    if grep -E 'FAIL|%Error|^ERROR:' "$out/$run.log"; then exit 1; fi
    grep -q '^PASS fresh ' "$out/$run.log"
done
iverilog -g2001 -Wall -o "$out/sim" -s tb_usb_fresh -f "$out/files.f" audit/usb_fresh.v >"$out/iv-compile.log" 2>&1
vvp "$out/sim" >"$out/iv.log"
tail -3 "$out/iv.log"
sha256sum -c --quiet "$out/sources"
python3 audit/usb_fresh.py "$out" "$out/report.json"
