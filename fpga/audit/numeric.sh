#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Pass the directory prepared by numeric.py. Run from fpga.
set -euo pipefail
out=$(realpath "$1")
grep '^rtl/' simulation/strip.f >"$out/files.f"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-dsp.XXXXXX")
verilator --binary --timing --language 1364-2001 -j 3 -Wno-fatal --top-module tb_numeric --Mdir "$obj" -f "$out/files.f" audit/numeric.v >"$out/compile.log" 2>&1
verilator --version >"$out/version"
sha256sum audit/numeric.v $(cat "$out/files.f") >"$out/inputs"
(cd "$out"; "$obj/Vtb_numeric" |tee numerical.log)
grep -q '^PASS numeric ' "$out/numerical.log"
sha256sum -c --quiet "$out/inputs"
