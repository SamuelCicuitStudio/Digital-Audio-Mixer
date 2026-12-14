#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
out=$(mktemp -d "$PWD/build/receiver.XXXXXX")
echo "$out"
root=$PWD
files=(rtl/core/crc32_byte.v rtl/ethernet/mac_rx.v audit/receiver.v)
sha256sum "${files[@]}" audit/receiver.py reference_models/{ethernet,pc_peer}.py >"$out/sources"
iverilog -g2001 -Wall -s tb_receiver -o "$out/sim" "${files[@]}"
(cd "$out"; python3 "$root/audit/receiver.py"; vvp sim |tee run.log)
grep -qx 'PASS receiver frames=277 accepted=129 malformed=18 refused=129 management=1' "$out/run.log"
if grep -q FAIL "$out/run.log"; then exit 1; fi
sha256sum -c --quiet "$out/sources"
iverilog -V 2>&1 | head -n 1 >"$out/version" || test -s "$out/version"
(cat "$out/version" "$out/run.log" "$out/sources"; cd "$out"; sha256sum cases.hex) >"$out/receiver.txt"
