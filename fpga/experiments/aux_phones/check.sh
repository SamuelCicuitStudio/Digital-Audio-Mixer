#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
work=$(mktemp -d "$PWD/build/aux-preview.XXXXXX")
echo "$work"
function bench(){
  local top=$1 files=$2
  shift 2
  iverilog -g2001 -Wall -s "$top" -o "$work/$top" -f "$files" "$@"
  (cd "$work" && vvp "./$top") | tee "$work/$top.log"
  grep -q '^PASS' "$work/$top.log" && ! grep -q 'FAIL' "$work/$top.log" || exit 1
}
aux=(-DBETTY_AUX_PREVIEW experiments/aux_phones/aux_listen.v)
bench tb_aux_phones simulation/system.f "${aux[@]}" experiments/aux_phones/tb_aux_phones.v
cp build/vectors/system.{cfg,dac,net,arp} "$work/"
bench tb_system simulation/system.f
mv "$work/tb_system.log" "$work/tb_system-normal.log"
bench tb_system simulation/system.f "${aux[@]}"
bench tb_flex simulation/flex.f
bench tb_guard simulation/guard.f
