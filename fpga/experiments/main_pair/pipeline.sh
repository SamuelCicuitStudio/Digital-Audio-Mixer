#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
work="${1:-$root/build/main-pair}"
mapfile -t rtl <simulation/system.f
files=("${rtl[@]/#/$root/}" "$root/experiments/main_pair/main_pair.v" "$root/experiments/main_pair/tb_main_pipeline.v")
cp build/vectors/system.{cfg,arp,dac,net} "$work/"
cd "$work"
iverilog -g2001 -Wall -s tb_main_pipeline -o pipe "${files[@]}"
vvp ./pipe >pipeline-iv.log
grep -E '^PASS|^ERROR|^FAIL|^SYSTEM' pipeline-iv.log
grep -q '^PASS system ' pipeline-iv.log
if grep -q '^ERROR' pipeline-iv.log; then exit 1; fi
verilator --public-flat-rw -Wno-fatal --binary --timing --language 1364-2001 --top-module tb_main_pipeline --Mdir pair_obj -j 2 "${files[@]}" >pipeline-compile.log 2>pipeline-lint.log
pair_obj/Vtb_main_pipeline >pipeline-vl.log
grep '^PASS system frames=60 .*peak=616 ' pipeline-vl.log
if grep -q '^ERROR' pipeline-vl.log; then exit 1; fi
diff <(grep -E '^(RESULT|PUBLISH|INHIBIT|SYSTEM|PASS)' pipeline-iv.log) <(grep -E '^(RESULT|PUBLISH|INHIBIT|SYSTEM|PASS)' pipeline-vl.log)
