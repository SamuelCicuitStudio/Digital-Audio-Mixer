#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Use the stub emitted by Vivado after IP synthesis. Only the reference
# buffer declaration is local. This does not model link training or DMA.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/native
iverilog -g2001 -Wall -DBETTY_HOST_FIXTURE -s tb_pcie -o build/native/stream rtl/synchronization/frame_fifo.v rtl/audio_interfaces/pcie_audio.v simulation/live/tb_pcie.v
vvp build/native/stream | tee build/native/stream.log
grep -q '^PASS pcie ' build/native/stream.log
test "$(wc -l < build/native/pcie-v1.txt)" = 512
test "$(wc -l < build/native/pcie-grants.txt)" = 5
w=build/native
printf '%s\n' '`timescale 1ns/1ps' 'module IBUFDS_GTE2(input I,IB,CEB,output O,ODIV2);endmodule' > "$w/clock.v"
flags=(-g2001 -Wall -DBETTY_PCIE -DBETTY_LIVE -DBETTY_AUX_PREVIEW -DBETTY_POWER_PREVIEW -DBETTY_PD_LIMITS)
iverilog "${flags[@]}" -s tb_live_c1 -o "$w/top" -f projects/vivado/live.f \
    experiments/power/betty_pd_guard.v rtl/audio_interfaces/pcie_audio.v \
    projects/vivado/betty_pcie_port.v "$w/clock.v" build/pc/betty_xdma/betty_xdma_stub.v simulation/live/tb_live_c1.v 2>"$w/top.compile" || { tail -30 "$w/top.compile"; exit 1; }
(cd build/vectors && vvp ../native/top) | tee "$w/top.log"
grep -q '^PASS native top ' "$w/top.log"
grep -q '^PASS live_c1 ' "$w/top.log"
