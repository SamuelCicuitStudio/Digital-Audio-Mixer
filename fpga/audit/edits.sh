#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
grep '^rtl/' simulation/strip.f >"$out/files.f"
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-edits.XXXXXX")
sha256sum audit/edits.v audit/edits.py $(cat "$out/files.f") >"$out/sources"
verilator --binary --timing --language 1364-2001 -j 3 -Wno-fatal --top-module tb_edits --Mdir "$obj" -f "$out/files.f" audit/edits.v >"$out/compile.log" 2>&1
verilator --version >"$out/version"
(cd "$out"; "$obj/Vtb_edits" |tee edits.log)
grep -qx 'PASS edits cases=9' "$out/edits.log"
sha256sum -c --quiet "$out/sources"
