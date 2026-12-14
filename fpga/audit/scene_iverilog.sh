#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Repeat the same six mixers and 64 delivery masks with four-state semantics.
set -euo pipefail
cd "$(dirname "$0")/.."
reference=$(realpath "$1")
out=$(realpath "$2")
mkdir "$out"
sha256sum -c --quiet "$reference/sources"
cp "$reference"/{sources,commands.hex,system.cfg,files.f} "$out/"
iverilog -V >"$out/iv.log" 2>&1
head -1 "$out/iv.log" >"$out/version"
iverilog -g2001 -Wall -s tb_scene_commit -o "$out/bench" -f "$out/files.f" audit/scene_commit.v >"$out/compile.log" 2>&1
(cd "$out"; vvp bench >run.log)
grep -x "PASS scene masks=64 reports=384 checks=8448" "$out/run.log"
python3 audit/scene_commit.py "$out" "$out/report.json"
grep '^ACK ' "$reference/run.log" >"$out/expected.log"
grep '^ACK ' "$out/run.log" >"$out/actual.log"
cmp "$out/expected.log" "$out/actual.log"
sha256sum -c --quiet "$out/sources"
echo 'PASS all 384 snapshots agree'
