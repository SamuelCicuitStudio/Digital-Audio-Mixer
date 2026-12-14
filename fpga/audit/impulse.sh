#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:-build/impulse}
mkdir -p "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
sha256sum $(cat "$out/files.f") audit/impulse.v >"$out/sources"
iverilog -g2001 -Wall -s tb_impulse -o "$out/sim" -f "$out/files.f" audit/impulse.v >"$out/compile.log" 2>&1
iverilog -V >"$out/version" 2>&1
cp build/vectors/system.cfg "$out"
(cd "$out";vvp sim |tee run.log)
sha256sum -c --quiet "$out/sources"
if grep -Eq 'FAIL|^ERROR' "$out/run.log"; then exit 1; fi
grep -qx 'PASS impulse cases=6' "$out/run.log"
