#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
test -s "$out/profiles.hex"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/{full_line.v,lanes.py,numeric.py,line_vectors.py,line_dsp.py,line_dsp.sh} simulation/system.f $(cat "$out/files.f") >"$out/sources"
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
root=$PWD
(cd "$out"; python3 "$root/audit/line_vectors.py")
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-live.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
    -j 3 --Mdir "$obj" -f "$out/files.f" "$out/tb_line_dsp.v" >"$out/compile.log" 2>&1
(cd "$out"; "$obj/Vtb_full_line" |tee run.log)
grep -qx 'PASS full_line rounds=9 checks=2808' "$out/run.log"
sha256sum -c --quiet "$out/sources"
