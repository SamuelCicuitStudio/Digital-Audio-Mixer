#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Repeat one 192 kHz scenario in the event-driven simulator.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(realpath "$1")
iv="$out/iv"
mkdir "$iv"
cp "$out"/{profiles.hex,line.hex,system.arp} "$iv/"
iverilog -V >"$iv/version" 2>&1
iverilog -g2001 -s tb_full_line -o "$iv/bench" -f "$out/keep.f" "$out/trial_top.v" "$out/tb_line_dsp.v"
(cd "$iv"; vvp bench +first=6 +stop=7 | tee iv.log)
grep -qx 'PASS full_line rounds=1 checks=312' "$iv/iv.log"
sha256sum -c --quiet "$out/sources"
(cd "$out"; sha256sum -c --quiet inputs)
