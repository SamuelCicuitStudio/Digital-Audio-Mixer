#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
out=$(mktemp -d build/rgmii.XXXXXX)
echo "Verification in $out"
common=(rtl/synchronization/frame_fifo.v rtl/ethernet/rgmii_rx.v)
iverilog -g2012 -s phy_mdio_tb -o "$out/mdio" rtl/ethernet/phy_mdio.v tests/phy_mdio_tb.v
vvp "$out/mdio" | tee "$out/mdio.log"
grep -q '^PASS MDIO ' "$out/mdio.log"
loop=(rtl/ethernet/{rgmii_tx,mac_rx,mac_tx,pcm_packet,playout}.v rtl/core/crc32_byte.v)
run() {
    local name=$1 bench=$2
    shift 2
    iverilog -g2012 -s "$bench" -o "$out/$name" "${common[@]}" "$@" "tests/$bench.v"
    vvp "$out/$name" | tee "$out/$name.log"
    grep -q '^PASS RGMII ' "$out/$name.log"
}
run receive rgmii_rx_tb
run budget rgmii_budget_tb "${loop[@]}" rtl/top/betty_network.v
run loop rgmii_loop_tb "${loop[@]}"
run stream rgmii_loop_tb -Prgmii_loop_tb.LIVE=1 "${loop[@]}"
if [[ -n ${XILINX_VIVADO:-} ]]; then
    src="$XILINX_VIVADO/data/verilog/src"
    cells=(-DSYNTHESIS -s glbl "$src/glbl.v" "$src/unisims/IDDR.v" "$src/unisims/IDELAYE2.v")
    run receive_ddr rgmii_rx_tb "${cells[@]}"
    run loop_ddr rgmii_loop_tb "${loop[@]}" "${cells[@]}" "$src/unisims/ODDR.v"
    run stream_ddr rgmii_loop_tb -Prgmii_loop_tb.LIVE=1 "${loop[@]}" "${cells[@]}" "$src/unisims/ODDR.v"
fi
