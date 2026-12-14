#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
src=("$PWD/rtl/top/betty_system.v" "$PWD/audit/boot_profile.v")
mkdir -p build/boot-profile
cd build/boot-profile
iverilog -g2001 -Wall -s tb_boot_profile -o boot "${src[@]}"
vvp boot >icarus.log
verilator -Wno-fatal --binary --timing --language 1364-2001 --top-module tb_boot_profile -j 2 "${src[@]}" >compile.log 2>lint.log
obj_dir/Vtb_boot_profile >verilator.log
for log in icarus.log verilator.log; do
  grep '^PASS 6 cold' "$log"
done
sha256sum "${src[@]}"
