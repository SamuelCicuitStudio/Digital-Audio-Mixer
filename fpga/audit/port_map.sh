#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Elaborate the timing-revision core for logical connectivity only.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$1
mkdir "$out"
grep '^rtl/' simulation/system.f > "$out/files.f"
rtl=$(xargs < "$out/files.f")
sha256sum $rtl simulation/system.f contracts/betty-system-v0.1.json > "$out/sources"
yosys -ql "$out/ports.log" -p "read_verilog -defer $rtl; hierarchy -check -top betty_system; proc; opt; check -assert; write_json $out/hier.json"
sha256sum -c --quiet "$out/sources"
echo "PASS hierarchy"
