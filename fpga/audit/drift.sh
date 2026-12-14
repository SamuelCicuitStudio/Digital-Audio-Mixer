#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:-build/drift}
mkdir -p "$out"
files=(rtl/synchronization/link_sync.v audit/drift.v)
sha256sum "${files[@]}" >"$out/sources"
iverilog -g2001 -Wall -s tb_drift -o "$out/sim" "${files[@]}"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-clocks.XXXXXX")
verilator --binary --timing --language 1364-2001 -j 2 -Wno-fatal --top-module tb_drift --Mdir "$obj" "${files[@]}" >"$out/compile.log" 2>&1
"$obj/Vtb_drift" >"$out/vl.log"
vvp "$out/sim" >"$out/iv.log"
diff <(grep -E '^(DRIFT|PASS|FAIL)' "$out/iv.log") <(grep -E '^(DRIFT|PASS|FAIL)' "$out/vl.log")
sha256sum -c --quiet "$out/sources"
grep -E '^PASS drift tests=72 held=[0-9]+ ticks=65536' "$out/iv.log"
