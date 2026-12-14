#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d "$PWD/build/soak.XXXXXX")
echo "Soak study in $out"
grep '^rtl/' simulation/system.f >"$out/line.f"
sha256sum audit/full_line.v audit/soak.py audit/line_vectors.py simulation/system.f $(cat "$out/line.f") >"$out/sources"
cp build/vectors/system.cfg "$out/"
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
python3 audit/soak.py "$out"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-soak.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
  -j 4 --Mdir "$obj" -f "$out/line.f" "$out/tb_soak.v" >"$out/compile.log" 2>&1
(cd "$out"; "$obj/Vtb_full_line" +first=7 +stop=8 | tee run.log)
sha256sum -c --quiet "$out/sources"
python3 audit/soak.py "$out" "$out/soak.json"
