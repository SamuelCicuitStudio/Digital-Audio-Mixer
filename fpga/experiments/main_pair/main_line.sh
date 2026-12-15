#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
base=experiments/main_pair
files=(rtl/core/crc32_byte.v rtl/dsp/arithmetic/round_sat.v "$base"/{group_sum,main_stream,main_node}.v)
testset=("${files[@]}" rtl/betty_link/protocol/link_codec.v rtl/betty_link/forwarding/link_path.v "$base/tb_main_line.v")
src=$PWD/$base
mkdir -p build
work=$(mktemp -d "$PWD/build/main-line.XXXXXX")
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-main-line.XXXXXX")
echo "Group Main evidence in $work"
sha256sum "${testset[@]}" "$base"/{group.py,main_line.py,main_line.sh} reference_models/link.py >"$work/sources"
{ iverilog -V 2>/dev/null | sed -n '1p'; verilator --version; yosys -V; } >"$work/versions.txt"
(cd "$work"; python3 "$src/main_line.py")
iverilog -g2001 -Wall -s tb_main_line -o "$work/bench" "${testset[@]}"
(cd "$work"; vvp bench >icarus.log; mv trace.txt icarus.txt; cmp expected.txt icarus.txt)
verilator -Wno-fatal --public-flat-rw --binary --timing --language 1364-2001 --top-module tb_main_line \
    --Mdir "$obj" -j 2 "${testset[@]}" >"$work/compile.log" 2>"$work/lint.log"
(cd "$work"; "$obj/Vtb_main_line" >verilator.log; mv trace.txt verilator.txt; cmp expected.txt verilator.txt)
yosys -ql "$work/synth.log" -p "read_verilog ${files[*]}; synth_xilinx -family xc7 -top main_node -noiopad -noclkbuf -flatten; check -assert; write_json $work/node.json"
sha256sum -c --quiet "$work/sources"
(cd "$work"; python3 "$src/main_line.py" main-line.json)
