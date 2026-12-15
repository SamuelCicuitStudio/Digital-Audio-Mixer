#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Generate independent traces for one unmodified BETTY implementation.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/usb_resume.{v,sh} simulation/system.f build/vectors/system.cfg $(cat "$out/files.f") >"$out/sources"
for d in iv vl; do
    mkdir "$out/$d"
    cp build/vectors/system.cfg "$out/$d"
done
iverilog -V >"$out/iv/version" 2>&1
verilator --version >"$out/vl/version"
iverilog -g2001 -Wall -o "$out/iv/sim" -s tb_usb_resume -f "$out/files.f" audit/usb_resume.v >"$out/iv/compile.log" 2>&1
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-resume.XXXXXX")
echo "$obj" >"$out/obj"
verilator --binary --timing --language 1364-2001 --top-module tb_usb_resume -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/files.f" audit/usb_resume.v >"$out/vl/compile.log" 2>&1
(cd "$out/vl"; "$obj/Vtb_usb_resume" | tee run.log)
(cd "$out/iv"; vvp sim | tee run.log)
sha256sum -c --quiet "$out/sources"
for d in iv vl; do
    grep -Fxq 'PASS usb_resume cases=4 interruptions=12 frames=236' "$out/$d/run.log"
    if grep -E 'FAIL|%Error|^ERROR:' "$out/$d/run.log"; then exit 1; fi
    cmp "$out/$d/system.cfg" build/vectors/system.cfg
done
cmp "$out/iv/wires.log" "$out/vl/wires.log"
python3 audit/usb_resume.py "$out" "$out/report.json"
