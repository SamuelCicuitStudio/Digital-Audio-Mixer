#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run both engines against the exact integrated RTL. No ISE project edits.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
out=$(mktemp -d "$PWD/build/duplex.XXXXXX")
echo "Local TDM comparison in $out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum audit/local_duplex.{v,sh} simulation/system.f build/vectors/system.cfg $(cat "$out/files.f") >"$out/sources"
cp build/vectors/system.cfg "$out"
iverilog -V >"$out/iv.version" 2>&1
verilator --version >"$out/vl.version"
iverilog -g2001 -Wall -o "$out/sim" -s tb_local_duplex -f "$out/files.f" audit/local_duplex.v >"$out/iv.compile" 2>&1
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-duplex.XXXXXX")
verilator --binary --timing --language 1364-2001 --top-module tb_local_duplex -Wno-fatal \
    -j 2 --Mdir "$obj" -f "$out/files.f" audit/local_duplex.v >"$out/vl.compile" 2>&1
(cd "$out"; vvp sim | tee iv.log; "$obj/Vtb_local_duplex" | tee vl.log)
sha256sum -c --quiet "$out/sources"
cmp build/vectors/system.cfg "$out/system.cfg"
for engine in iv vl; do
    log="$out/$engine.log"
    if grep -E 'FAIL|%Error|^ERROR:' "$log"; then exit 1; fi
    grep -E '^(DUPLEX |STAGE |PASS )' "$log" >"$out/$engine.rows"
    grep -qx 'PASS local_duplex cases=10' "$log"
    for rate in 48000 96000; do
        grep -qx "STAGE rate=$rate FLEX_in=6 AUX=6 main=2 returns=6 detach=0 frames=32 bits_per_output=16384" "$log"
        grep -qx "STAGE rate=$rate FLEX_in=6 AUX=6 main=2 returns=0 detach=1 frames=32 bits_per_output=16384" "$log"
        for n in 12 8 0; do
            grep -qx "DUPLEX rate=$rate FLEX_in=$n playback_rows=12 frames=32 bits_per_output=16384" "$log"
        done
    done
done
diff -u "$out/iv.rows" "$out/vl.rows"
{
    head -n 1 "$out/iv.version"
    head -n 1 "$out/vl.version"
    cat "$out/iv.rows" "$out/sources"
} >"$out/evidence.txt"
