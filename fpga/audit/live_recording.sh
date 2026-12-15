#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir "$1"
python3 audit/live_recording.py generate "$1"
out=$(realpath "$1")
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/live_recording.v simulation/system.f $(cat "$out/files.f") >"$out/sources"
verilator --version >"$out/version"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-live.XXXXXX")
echo "$obj" >"$out/obj"
verilator --binary --timing --language 1364-2001 --top-module tb_live_recording -Wno-fatal \
    -j 1 --Mdir "$obj" -f "$out/files.f" audit/live_recording.v >"$out/compile.log" 2>&1 || { tail -9 "$out/compile.log"; exit 1; }
(cd "$out"; "$obj/Vtb_live_recording" | tee run.log)
sha256sum -c --quiet "$out/sources"
grep -Fxq "PASS live_recording rates=2 modes=3 ticks=192" "$out/run.log"
mkdir "$out/iv"
iverilog -V >"$out/iv/version" 2>&1
iverilog -g2001 -s tb_live_recording -o "$out/iv/sim" -f "$out/files.f" audit/live_recording.v
cp "$out/voice.hex" "$out/iv"
(cd "$out/iv"; vvp sim | tee run.log)
sha256sum -c --quiet "$out/sources"
grep -Fxq "PASS live_recording rates=2 modes=3 ticks=192" "$out/iv/run.log"
cmp "$out/capture.log" "$out/iv/capture.log"
python3 audit/live_recording.py review "$out"
