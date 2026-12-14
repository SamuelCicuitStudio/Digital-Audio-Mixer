#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out"
sources=(rtl/core/crc32_byte.v rtl/betty_link/protocol/link_codec.v rtl/betty_link/forwarding/link_path.v rtl/ethernet/playout.v audit/prefetch.v)
sha256sum "${sources[@]}" >"$out/sources"
case "$2" in
  verilator)
    obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-prefetch.XXXXXX")
    verilator --binary --timing --language 1364-2001 -j 2 -Wno-fatal --top-module tb_prefetch --Mdir "$obj" "${sources[@]}" >"$out/compile.log" 2>&1
    verilator --version >"$out/version"
    cmd=("$obj/Vtb_prefetch");;
  iverilog)
    iverilog -g2001 -Wall -s tb_prefetch -o "$out/tb" "${sources[@]}"
    iverilog -V >"$out/iv.log" 2>&1
    head -n 1 "$out/iv.log" >"$out/version"
    cmd=(vvp "$out/tb");;
  *) exit 2;;
esac
"${cmd[@]}" |tee "$out/run.log"
grep -qx 'PASS prefetch layouts=126 frames=2394 word_checks=344736 reset_writes=256' "$out/run.log"
if grep -q FAIL "$out/run.log"; then exit 1; fi
sha256sum -c --quiet "$out/sources"
cat "$out/version" "$out/run.log" "$out/sources" >"$out/report.txt"
