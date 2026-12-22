#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
work=$(mktemp -d "$PWD/build/power.XXXXXX")
echo "$work"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Policy/control,tests/control}.c -o "$work/control"
"$work/control"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Policy/{power_policy,pd_monitor},Drivers/TPS25751/snapshot,tests/pd_monitor}.c -o "$work/pd_monitor"
"$work/pd_monitor"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Policy/{power_policy,cooling},tests/cooling}.c -o "$work/cooling"
"$work/cooling"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Policy/power_policy,tests/power}.c -o "$work/policy"
"$work/policy" 2>&1 > "$work/firmware.txt" | tee "$work/contracts.log"
grep -q '^PASS 45 W fixed contracts:' "$work/contracts.log"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Services/wav,tests/wav}.c -o "$work/wav"
"$work/wav"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Services/usb_audio,tests/usb_audio}.c -o "$work/usb"
"$work/usb"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/stm32/{Policy/update,tests/update}.c -o "$work/update"
"$work/update"
echo "PASS MCU role examples, AC loss, 28672 input combinations and uncommissioned limits"
iverilog -Wall -g2001 -s tb_power -o "$work/power" experiments/power/{betty_power_lease,tb_power}.v
(cd "$work" && vvp ./power) | tee "$work/result.log"
grep -q '^PASS' "$work/result.log"
iverilog -g2001 -s tb_storage -DBETTY_POWER_PREVIEW -DBETTY_AUX_PREVIEW -f simulation/system.f \
    experiments/aux_phones/aux_listen.v experiments/power/{betty_power_lease,tb_storage}.v -o "$work/system"
vvp "$work/system" | tee "$work/storage.log"
grep -q '^PASS' "$work/storage.log"
iverilog -g2001 -s tb_dual_port -DBETTY_POWER_PREVIEW -DBETTY_AUX_PREVIEW -DBETTY_FX3 \
    -f simulation/system.f rtl/audio_interfaces/fx3_pcm.v experiments/aux_phones/aux_listen.v \
    experiments/power/{betty_power_lease,tb_dual_port}.v -o "$work/dual"
vvp "$work/dual" | tee "$work/dual.log"
grep -q '^PASS independent HOST' "$work/dual.log"
yosys -q -p "read_verilog experiments/power/betty_power_lease.v; synth -top betty_power_lease; check -assert"
echo 'PASS system elaboration and power lease synthesis'
iverilog -g2001 -Wall -s tb_pd -o "$work/pd" experiments/power/{betty_power_lease,betty_pd_guard,tb_pd}.v
vvp "$work/pd" | tee "$work/pd.log"
grep -q '^PASS 4096 powered masks' "$work/pd.log"
yosys -q -p "read_verilog experiments/power/betty_pd_guard.v; synth -top betty_pd_guard; check -assert"
iverilog -g2001 -DBETTY_FX3 -DBETTY_LIVE -DBETTY_AUX_PREVIEW -DBETTY_POWER_PREVIEW -DBETTY_PD_LIMITS \
    -s tb_live_c1 -o "$work/top" -f projects/vivado/live.f experiments/power/betty_pd_guard.v simulation/live/tb_live_c1.v
(cd build/vectors && vvp "$work/top") | tee "$work/top.log"
grep -q '^PASS PD limited SPI' "$work/top.log"
grep -q '^PASS live_c1' "$work/top.log"
echo 'PASS PD guard synthesis and C1 opt-in elaboration'
