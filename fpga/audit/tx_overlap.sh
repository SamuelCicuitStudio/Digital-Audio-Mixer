#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Use the frozen Z input tree, including the MAC before double buffering.
set -euo pipefail
cd "$(dirname "$0")/.."
baseline=${1:-build/vivado/z4/inputs}
out=$(mktemp -d build/tx-overlap.XXXXXX)
for mod in mac_tx pcm_packet; do
    file=rtl/ethernet/$mod.v
    hash=$(awk -F'"' -v file="$file" '$2==file { print $4 }' reports/audit/regression-Z.json)
    echo "$hash  $baseline/$file" | sha256sum --check --quiet
    sed "s/^module $mod /module ${mod}_z /" "$baseline/$file" >"$out/$mod.v"
done
for n in 12 72; do
    iverilog -g2001 -Wall -s tb_tx_overlap -Ptb_tx_overlap.N=$n -o "$out/test" \
        rtl/core/crc32_byte.v rtl/ethernet/{pcm_packet,mac_tx}.v "$out"/*.v audit/tx_overlap.v
    vvp "$out/test" | tee "$out/$n.log"
    grep -q "^PASS tx_overlap channels=$n " "$out/$n.log"
done
