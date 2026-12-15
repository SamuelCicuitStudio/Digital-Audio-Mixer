#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/scene_loop.{v,py,sh} simulation/system.f $(cat "$out/files.f") \
    reference_models/{control,scene_session,fixed_point/fabric}.py >"$out/sources"
python3 audit/scene_loop.py "$out"
iverilog -V >"$out/iv.version" 2>&1
iverilog -g2001 -Wall -s tb_scene_loop -o "$out/bench" -f "$out/files.f" audit/scene_loop.v >"$out/iv-compile.log" 2>&1
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-loop.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/vl.version"
verilator --binary --timing --language 1364-2001 --top-module tb_scene_loop -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/files.f" audit/scene_loop.v >"$out/vl-compile.log" 2>&1
(cd "$out"; "$obj/Vtb_scene_loop" >vl.log)
grep -x 'PASS loop cases=16 pairs=576 checks=1152' "$out/vl.log"
(cd "$out"; vvp bench >iv.log)
grep -x 'PASS loop cases=16 pairs=576 checks=1152' "$out/iv.log"
sha256sum -c --quiet "$out/sources"
python3 audit/scene_loop.py "$out" "$out/report.json"
