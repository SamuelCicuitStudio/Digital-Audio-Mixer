#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
base=experiments/main_pair
out=$(realpath "$1")
obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-upload.XXXXXX")
rtl=(rtl/dsp/dynamics/strip_bank.v "$base"/{pa_profile,tb_pa_profile}.v)
sha256sum "$base/pa_profile.sh" "${rtl[@]}" >"$out/guard.sources"
iverilog -V >"$out/guard.version" 2>&1
verilator --version >>"$out/guard.version"
iverilog -g2001 -s tb_pa_profile -o "$obj/loader" "${rtl[@]}"
(cd "$out"; vvp "$obj/loader" >guard.iv)
verilator --binary --timing --language 1364-2001 -Wno-fatal --top-module tb_pa_profile \
    -j 1 --Mdir "$obj" "${rtl[@]}" >"$out/guard.compile" 2>"$out/guard.lint"
(cd "$out"; "$obj/Vtb_pa_profile" >guard.vl)
for log in "$out/guard.iv" "$out/guard.vl"; do
    grep -x 'PASS pa_profile legal=90 denied=28' "$log"
done
sha256sum -c --quiet "$out/guard.sources"
(cd "$out"; sha256sum -c --quiet inputs)
