#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/{full_line.v,roster.py,roster.sh,line_vectors.py} reference_models/{pc_peer,ethernet}.py simulation/system.f build/vectors/system.{arp,cfg} $(cat "$out/files.f") >"$out/sources"
python3 audit/roster.py "$out"
root=$PWD
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
cp build/vectors/system.cfg "$out/"
(cd "$out"; python3 "$root/audit/line_vectors.py")
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-roster.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
    -j 3 --Mdir "$obj" -f "$out/files.f" "$out/roster.v" >"$out/compile.log" 2>&1
for u in 2 3 4 5 6;do
    mkdir "$out/$u"
    (cd "$out/$u"; cp ../{system.cfg,system.arp,line.hex} .
     "$obj/Vtb_full_line" +units="$u" >run.log
     grep "^PASS roster " run.log)
done
sha256sum -c --quiet "$out/sources"
python3 audit/roster.py "$out" "$out/report.json"
