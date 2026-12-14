#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Replay the complete six-unit test against the earlier eight-band schedule.
set -euo pipefail
cd "$(dirname "$0")/.."
study=$1/b8_p206_n8
out=$2
test -s "$out/profiles.hex"
test -s "$study/system_mixer.v"
test ! -e "$out/run.log"
cp "$out/tb_line_dsp.v" "$out/baseline.v"
sed 's/maximum\[u\]!==616/maximum[u]!==592/' "$out/baseline.v" > "$out/tb_line_dsp.v"
grep '^rtl/' simulation/system.f | sed "s@^rtl/mixer/system_mixer.v\$@$study/system_mixer.v@" >"$out/files.f"
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
root=$PWD
(cd "$out"; python3 "$root/audit/line_vectors.py")
sha256sum audit/{eq_line.sh,eq_fallback.py,full_line.v,lanes.py,numeric.py,line_vectors.py,line_dsp.py} simulation/system.f \
    $(cat "$out/files.f") "$out"/{tb_line_dsp.v,profiles.hex,system.arp,line.hex,baseline.v,files.f} >"$out/sources"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-eqline.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
    -j 3 --Mdir "$obj" -f "$out/files.f" "$out/tb_line_dsp.v" >"$out/compile.log" 2>&1
(cd "$out"; "$obj/Vtb_full_line" | tee run.log)
grep -qx 'PASS full_line rounds=9 checks=2808' "$out/run.log"
sha256sum -c --quiet "$out/sources"
