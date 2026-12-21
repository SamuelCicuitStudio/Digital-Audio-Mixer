#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
d=$(mktemp -d "$PWD/build/eq-compare.XXXXXX")
trap 'rm -f "$d/core" "$d/old.v"; rmdir "$d"' EXIT
sed 's/^module strip_eq #/module previous_strip_eq #/' audit/ae/strip_eq.v.ae > "$d/old.v"
iverilog -g2012 -s tb_eq_compare -o "$d/core" \
    rtl/dsp/arithmetic/round_sat.v rtl/dsp/filters/filter_dot.v \
    "$d/old.v" rtl/dsp/filters/strip_eq.v simulation/live/tb_eq_compare.v
vvp "$d/core"
