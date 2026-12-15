#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
shift
mkdir -p "$out"
grep '^rtl/' simulation/group.f >"$out/files.f"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-flight.XXXXXX")
sha256sum audit/flight.v $(cat "$out/files.f") >"$out/sources"
verilator --binary --timing --language 1364-2001 -j 3 -Wno-fatal --top-module tb_flight --Mdir "$obj" -f "$out/files.f" audit/flight.v >"$out/compile.log" 2>&1
verilator --version >"$out/version"
echo "$obj" >"$out/obj"
"$obj/Vtb_flight" "$@" |tee "$out/run.log"
expected='PASS flight rates=3 delays=177 frames=7965'
if [[ " $* " == *" +split "* ]]; then expected='PASS flight rates=3 delays=177 sweeps=2 frames=15930'; fi
grep -Fxq "$expected" "$out/run.log"
if grep -Eq 'FAIL|^%Error' "$out/run.log"; then exit 1; fi
sha256sum -c --quiet "$out/sources"
