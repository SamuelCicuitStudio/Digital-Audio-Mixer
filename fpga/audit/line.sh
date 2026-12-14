#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Six full mixers, three rates and three PC locations. The optional second
# and third arguments select a half-open interval of scenarios [0,9).
set -euo pipefail
cd "$(dirname "$0")/.."
engine=${1:-verilator}
first=${2:-0}
stop=${3:-9}
[[ "$first" =~ ^[0-8]$ && "$stop" =~ ^[1-9]$ && "$stop" -gt "$first" ]] || exit 2
mkdir -p build
out=$(mktemp -d "$PWD/build/line.XXXXXX")
echo "Line simulation in $out"
grep '^rtl/' simulation/system.f >"$out/line.f"
sha256sum audit/full_line.v audit/line_vectors.py simulation/system.f $(cat "$out/line.f") >"$out/sources"
cp build/vectors/system.cfg "$out/"
# The management writer receives just the 60-byte body, excluding Ethernet
# preamble and FCS. The integrated MAC generates both on transmit.
sed -n '9,68p' build/vectors/system.arp >"$out/system.arp"
root=$PWD
(cd "$out"; python3 "$root/audit/line_vectors.py")
case "$engine" in
    verilator)
        obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-line.XXXXXX")
        verilator --version >"$out/version"
        verilator --binary --timing --language 1364-2001 --top-module tb_full_line -Wno-fatal \
            -j 4 --Mdir "$obj" -f "$out/line.f" audit/full_line.v >"$out/compile.log" 2>&1
        command=("$obj/Vtb_full_line")
        ;;
    iverilog)
        iverilog -V >"$out/version" 2>&1
        iverilog -g2001 -Wall -o "$out/six" -s tb_full_line -f "$out/line.f" audit/full_line.v >"$out/compile.log" 2>&1
        command=(vvp six)
        ;;
    *) exit 2;;
esac
(cd "$out"; "${command[@]}" "+first=$first" "+stop=$stop" | tee run.log)
sha256sum -c --quiet "$out/sources"
rounds=$((stop-first))
grep -qx "PASS full_line rounds=$rounds checks=$((312*rounds))" "$out/run.log"
if grep -E 'FAIL|%Error|^ERROR:' "$out/run.log"; then exit 1; fi
