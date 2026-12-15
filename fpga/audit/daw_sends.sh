#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run from fpga/ with a new build directory.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin=${PYTHON:-python3}
mkdir -p build
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/daw_sends.v simulation/system.f $(cat "$out/files.f") >"$out/sources"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-aux.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
iverilog -V >"$out/iv.version" 2>&1
iverilog -g2001 -Wall -o "$out/sim" -s tb_daw_sends -f "$out/files.f" audit/daw_sends.v >"$out/iv.compile" 2>&1
verilator --binary --timing --language 1364-2001 --top-module tb_daw_sends -Wno-fatal \
    -j 1 --Mdir "$obj" -f "$out/files.f" audit/daw_sends.v >"$out/vl.compile" 2>&1
sha256sum -c --quiet "$out/sources"
"$python_bin" audit/daw_sends.py generate "$1"
(cd "$out"; "$obj/Vtb_daw_sends" | tee run.log)
grep -Fxq 'PASS daw_sends rates=2 ticks=64 frames=48' "$out/run.log"
mkdir "$out/iv"
cp "$out"/*.hex "$out/iv/"
(cd "$out/iv"; vvp ../sim | tee run.log)
grep -Fxq 'PASS daw_sends rates=2 ticks=64 frames=48' "$out/iv/run.log"
sha256sum -c --quiet "$out/sources"
cmp "$out/capture.log" "$out/iv/capture.log"
"$python_bin" audit/daw_sends.py review "$1"
