#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run from a checkout with the original timing revision in its Git history.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
out=$(mktemp -d "$PWD/build/idle.XXXXXX")
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-idle.XXXXXX")
echo "Idle report in $out"
base=rtl/betty_link/management/gateway.v
crc=rtl/core/crc32_byte.v
bench=audit/idle_scan.v
git show "8461e05:fpga/$base" >"$out/original.v"
sha256sum "$crc" "$base" "$bench" audit/idle_scan.sh >"$out/sources"
{
    iverilog -V 2>/dev/null | sed -n '1p'
    verilator --version
    (cd "$out"; sha256sum original.v)
    cat "$out/sources"
} >"$out/result.txt"
iverilog -g2001 -Wall -s tb_idle_scan -DOLD_GATEWAY -o "$out/old" "$crc" "$out/original.v" "$bench"
vvp "$out/old" +quick >"$out/negative.log"
grep -Fx 'FAIL idle_scan reason=2 units=6 leader=2 pc=5 link=-1 damage=0 round=0 owner=000100' "$out/negative.log" | head -1 | sed 's/^/Negative control on 8461e05: /' >>"$out/result.txt"
iverilog -g2001 -Wall -s tb_idle_scan -o "$out/bench" "$crc" "$base" "$bench"
vvp "$out/bench" +quick >"$out/quick.log"
grep -Fx 'PASS idle_scan claims=6 idle=1 faults=20 restores=40 frames=1498 slowest=6' "$out/quick.log" | sed 's/^/Icarus: /' >>"$out/result.txt"
verilator --binary --timing --language 1364-2001 -Wno-fatal --top-module tb_idle_scan \
    --Mdir "$obj" -j 1 "$crc" "$base" "$bench" >"$out/build.log" 2>"$out/lint.log"
"$obj/Vtb_idle_scan" >"$out/matrix.log"
grep -Fx 'PASS idle_scan claims=90 idle=20 faults=280 restores=560 frames=21140 slowest=10' "$out/matrix.log" | sed 's/^/Verilator: /' >>"$out/result.txt"
if grep -E 'FAIL|ERROR' "$out/quick.log" "$out/matrix.log"; then exit 1; fi
sha256sum -c --quiet "$out/sources"
cat "$out/result.txt"
