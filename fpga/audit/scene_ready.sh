#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
git show 5fafad5:fpga/reference_models/scene_session.py >"$out/before.py"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/scene_ready.{v,py,sh} simulation/system.f $(cat "$out/files.f") \
    reference_models/{control,scene_session,fixed_point/fabric}.py \
    tests/regression/test_scene_authority.py build/vectors/system.cfg >"$out/sources"
cp build/vectors/system.cfg "$out/"
python3 audit/scene_ready.py "$out"
iverilog -V >"$out/iv.version" 2>&1
iverilog -g2001 -Wall -s tb_scene_ready -o "$out/bench" -f "$out/files.f" audit/scene_ready.v >"$out/iv-compile.log" 2>&1
(cd "$out"; vvp bench >iv.log)
grep -x "PASS scene_ready cases=25 checks=525" "$out/iv.log"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-ready.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/vl.version"
verilator --binary --timing --language 1364-2001 --top-module tb_scene_ready -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/files.f" audit/scene_ready.v >"$out/vl-compile.log" 2>&1
(cd "$out"; "$obj/Vtb_scene_ready" >vl.log)
grep -x "PASS scene_ready cases=25 checks=525" "$out/vl.log"
sha256sum -c --quiet "$out/sources"
python3 audit/scene_ready.py "$out" "$out/report.json"
