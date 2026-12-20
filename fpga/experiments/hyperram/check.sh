#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
work=$(mktemp -d "$PWD/build/hyperram.XXXXXX")
cd experiments/hyperram
for fixed in 1 0; do
    iverilog -Wall -g2001 -s tb_hyperram -Ptb_hyperram.FIXED=$fixed -o "$work/mem" betty_hyperram.v tb_hyperram.v
    vvp "$work/mem" | tee "$work/$fixed.log"
    grep -q '^PASS' "$work/$fixed.log"
done
iverilog -Wall -g2001 -s tb_burst -o "$work/burst" betty_hyperram.v tb_burst.v
vvp "$work/burst" | tee "$work/burst.log"
grep -q '^PASS three PHY-side transfer lengths' "$work/burst.log"
yosys -q -p "read_verilog betty_hyperram.v; synth -top betty_hyperram; check -assert; stat" -l "$work/synth.log"
echo "PASS generic synthesis $work"
