#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
grep '^rtl/' simulation/system.f >"$out/files.f"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-lanes.XXXXXX")
sha256sum audit/lanes.v audit/lanes.py audit/numeric.py $(cat "$out/files.f") >"$out/sources"
verilator --binary --timing --language 1364-2001 -j 4 -Wno-fatal --top-module tb_lanes --Mdir "$obj" -f "$out/files.f" audit/lanes.v >"$out/compile.log" 2>&1
verilator --version >"$out/version"
(cd "$out"; "$obj/Vtb_lanes" |tee lanes.log)
if grep -Eq 'FAIL|^%Error' "$out/lanes.log"; then exit 1; fi
grep -qx 'PASS lanes checks=25344 silent=6336 profiles=36' "$out/lanes.log"
sha256sum -c --quiet "$out/sources"
