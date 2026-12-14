#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/scene_commit.{v,py,sh} simulation/system.f $(cat "$out/files.f") reference_models/{control,scene_session,fixed_point/fabric}.py build/vectors/system.cfg >"$out/sources"
python3 audit/scene_commit.py "$out"
cp build/vectors/system.cfg "$out/"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-scene.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_scene_commit -Wno-fatal \
    -j 3 --Mdir "$obj" -f "$out/files.f" audit/scene_commit.v >"$out/compile.log" 2>&1
(cd "$out"; "$obj/Vtb_scene_commit" >run.log)
grep -x "PASS scene masks=64 reports=384 checks=8448" "$out/run.log"
sha256sum -c --quiet "$out/sources"
python3 audit/scene_commit.py "$out" "$out/report.json"
