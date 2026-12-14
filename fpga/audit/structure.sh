#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run in fpga. Use an empty directory for each revision. No vendor IP,
# pin allocation, place/route or bitstream generation.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:-build/structure}
mkdir -p "$out"
grep '^rtl/' simulation/system.f >"$out/files.f"
yosys -V >"$out/tools"
verilator --version >>"$out/tools"
# Older Verilator releases treat mailbox as a type even in 1364 mode.
# Lexical substitution only in two disposable lint inputs.
: >"$out/lint.f"
while read -r f; do
  if grep -qw mailbox "$f"; then
    copy="$out/${f##*/}"
    sed 's/\bmailbox\b/control_ram/g' "$f" > "$copy"
    echo "$copy" >>"$out/lint.f"
  else
    echo "$f" >>"$out/lint.f"
  fi
done <"$out/files.f"
verilator --lint-only -Wall -Wno-fatal --language 1364-2001 --top-module betty_system -f "$out/lint.f" >"$out/lint.log" 2>&1
rtl=$(xargs <"$out/files.f")
# Parameter specialization before lowering avoids a signedness assertion
# in Yosys 0.33 for the uninstantiated historical stereo default.
yosys -ql "$out/hier.log" -p "read_verilog -defer $rtl; hierarchy -check -top betty_system; proc; opt; check -assert; stat; write_json $out/hier.json"
yosys -ql "$out/map.log" -p "read_verilog -defer $rtl; synth_xilinx -family xc7 -top betty_system -noiopad -noclkbuf; tee -o $out/xc7.json stat -json"
python3 audit/structure.py "$out" "${2:-$out/structure.json}"
