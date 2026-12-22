#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run after fpga/scripts/prepare.py. Use the integrated implementation flags.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/live
mkdir -p "$out"
flags=(-DBETTY_POWER_PREVIEW -DBETTY_AUX_PREVIEW -DBETTY_FX3)
run_case() {
    local name=$1 pattern=$2
    shift 2
    iverilog "$@" -o "$out/$name"
    local args=()
    if [[ $name == fx3 ]]; then args+=(+trace=../live/fx3-samples.bin); fi
    (cd build/vectors && vvp "../live/$name" "${args[@]}") | tee "$out/$name.log"
    grep -q "^PASS $pattern" "$out/$name.log"
    if grep -Eq 'FAIL|ERROR:|FATAL:' "$out/$name.log"; then exit 1; fi
}
run_case fx3 'FX3 96 duplex' -g2012 -s fx3_pcm_tb rtl/synchronization/frame_fifo.v \
    rtl/audio_interfaces/fx3_pcm.v tests/fx3_pcm_tb.v
"${CC:-cc}" -std=c11 -Wall -Wextra -Werror ../firmware/fx3/{test_uac2,uac2,stream,period}.c -o "$out/fx3-clock"
"$out/fx3-clock" "$out/fx3-samples.bin" | tee "$out/fx3-clock.log"
"${CC:-cc}" -std=c11 -Wall -Wextra -Werror ../firmware/fx3/{test_period,uac2,stream,period}.c -o "$out/fx3-period"
"$out/fx3-period" | tee "$out/fx3-period.log"
run_case dual_port 'independent HOST' -g2001 "${flags[@]}" -s tb_dual_port -f simulation/system.f \
    rtl/audio_interfaces/fx3_pcm.v experiments/aux_phones/aux_listen.v \
    experiments/power/{betty_power_lease,tb_dual_port}.v
run_case top 'live_c1 rates=2' -g2001 "${flags[@]}" -DBETTY_LIVE -DBETTY_PD_LIMITS \
    -s tb_live_c1 -f projects/vivado/live.f experiments/power/betty_pd_guard.v simulation/live/tb_live_c1.v
grep -q '^PASS PD limited SPI admission and revocation' "$out/top.log"
grep -q '^PASS live SPI PHY release, missing response and disable' "$out/top.log"
grep -q '^PASS live muted SPI to RGMII loop and mailbox flush' "$out/top.log"
