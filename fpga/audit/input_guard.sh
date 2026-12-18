#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
out=$(mktemp -d build/input-guard.XXXXXX)
grep '^rtl/' simulation/system.f > "$out/files.f"
for test in input_guard guard_system; do
    bench=audit/input_guard.v
    if [[ $test == guard_system ]]; then bench=audit/input_guard_system.v; fi
    iverilog -g2001 -s "tb_$test" -o "$out/test" -f "$out/files.f" "$bench"
    vvp "$out/test" | tee "$out/$test.log"
    grep -q "^PASS $test " "$out/$test.log"
done
