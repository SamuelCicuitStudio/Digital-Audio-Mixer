#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$1
mkdir -p "$out"
src="rtl/top/betty_system.v audit/flex_proof.v"
sha256sum $src > "$out/inputs"
yosys -V > "$out/version"
run_proof() {
    local label=$1 flags=$2
    yosys -ql "$out/$label.log" -p "read_verilog -defer $src; prep -top flex_proof -flatten; sat -seq 2 -prove-skip 1 $flags -show-inputs -show-outputs" || { tail -32 "$out/$label.log"; return 1; }
    grep 'SAT proof finished' "$out/$label.log"
}
run_proof base '-set-at 1 rst 1 -prove step 1 -verify'
run_proof inductive '-set-at 1 invariant 1 -prove step 1 -verify'
run_proof witness '-set-at 1 invariant 1 -prove negative 1 -falsify'
run_proof containment '-set-at 1 fault 1 -prove contained 1 -verify'
run_proof stuck '-set-at 1 fault 1 -prove escaped 1 -falsify'
sha256sum -c --quiet "$out/inputs"
sha256sum rtl/top/betty_system.v audit/flex_limits.v >"$out/limits.sources"
iverilog -V > "$out/iv.version" 2>&1
iverilog -g2001 -Wall -s tb_flex_limits -o "$out/limits" rtl/top/betty_system.v audit/flex_limits.v
(cd "$out"; vvp limits >limits.log)
sha256sum -c --quiet "$out/limits.sources"
python3 audit/flex_limits.py "$out" "$out/limits.json"
