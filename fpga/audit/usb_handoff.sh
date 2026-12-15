#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Keep the six complete FPGA instances in one simulation.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/usb_handoff.{v,sh} simulation/system.f build/vectors/system.cfg $(cat "$out/files.f") >"$out/sources"
cp build/vectors/system.cfg "$out"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-handoff.XXXXXX")
echo "$obj" >"$out/obj"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_usb_handoff -Wno-fatal \
    -j 1 --Mdir "$obj" -f "$out/files.f" audit/usb_handoff.v >"$out/compile.log" 2>&1
(cd "$out"; "$obj/Vtb_usb_handoff" | tee run.log)
sha256sum -c --quiet "$out/sources"
cmp "$out/system.cfg" build/vectors/system.cfg
if grep -E 'FAIL|%Error|^ERROR:' "$out/run.log"; then exit 1; fi
grep -Fxq 'PASS handoff moves=12 sessions=14 frames=504 return_checks=2520' "$out/run.log"
