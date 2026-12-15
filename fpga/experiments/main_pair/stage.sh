#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
base=experiments/main_pair
out=$(realpath "$1")
test -s "$out/trial_top.v"
grep '^rtl/' simulation/system.f >"$out/files.f"
grep -vx 'rtl/top/betty_system.v' "$out/files.f" >"$out/keep.f"
test "$(grep -c '^rtl/top/betty_system.v$' "$out/files.f")" = 1
add=("$base"/{group_sum,main_stream,main_node,main_pair,stage}.v)
sha256sum audit/{full_line.v,lanes.py,numeric.py,line_vectors.py,line_dsp.py} \
    "$base"/{stage.py,stage_probe.vh,stage.sh} "${add[@]}" simulation/system.f \
    reference_models/{fixed_point/strip.py,floating_point/mono.py,floating_point/strip.py,ethernet.py,pc_peer.py} \
    $(cat "$out/files.f") >"$out/sources"
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
root=$PWD
(cd "$out"; python3 "$root/audit/line_vectors.py"; sha256sum trial_top.v tb_line_dsp.v profiles.hex system.arp line.hex >inputs)
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-stage.XXXXXX")
echo "$obj" >"$out/object"
verilator --version >"$out/version"
verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/keep.f" "${add[@]}" "$out/trial_top.v" "$out/tb_line_dsp.v" \
    >"$out/compile.log" 2>"$out/lint.log" || { tail -20 "$out/lint.log"; exit 1; }
(cd "$out"; "$obj/Vtb_full_line" | tee run.log; sha256sum -c --quiet inputs)
grep -qx 'PASS full_line rounds=9 checks=2808' "$out/run.log"
mkdir -p "$out/dense"
cp "$out"/{profiles.hex,system.arp,line.hex} "$out/dense/"
(cd "$out/dense"; "$obj/Vtb_full_line" +dense | tee run.log)
grep -qx 'PASS full_line rounds=9 checks=2808' "$out/dense/run.log"
for name in profiles.hex system.arp line.hex; do
    cmp "$out/$name" "$out/dense/$name"
done
sha256sum -c --quiet "$out/sources"
