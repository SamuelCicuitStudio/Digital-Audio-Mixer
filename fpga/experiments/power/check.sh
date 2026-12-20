#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
work=$(mktemp -d "$PWD/build/power.XXXXXX")
echo "$work"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/{stm32/Policy/control,tests/control}.c -o "$work/control"
"$work/control"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/{stm32/Policy/{power_policy,cooling},tests/cooling}.c -o "$work/cooling"
"$work/cooling"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/{stm32/Policy/power_policy,tests/power}.c -o "$work/policy"
"$work/policy" > "$work/firmware.txt"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/{stm32/Policy/wav,tests/wav}.c -o "$work/wav"
"$work/wav"
cc -std=c11 -Wall -Wextra -pedantic -Werror ../firmware/{stm32/Policy/update,tests/update}.c -o "$work/update"
"$work/update"
echo "PASS MCU role examples, AC loss, 28672 input combinations and uncommissioned limits"
iverilog -Wall -g2001 -s tb_power -o "$work/power" experiments/power/{betty_power_lease,tb_power}.v
(cd "$work" && vvp ./power) | tee "$work/result.log"
grep -q '^PASS' "$work/result.log"
iverilog -g2001 -s tb_storage -DBETTY_POWER_PREVIEW -DBETTY_AUX_PREVIEW -f simulation/system.f \
    experiments/aux_phones/aux_listen.v experiments/power/{betty_power_lease,tb_storage}.v -o "$work/system"
vvp "$work/system" | tee "$work/storage.log"
grep -q '^PASS' "$work/storage.log"
yosys -q -p "read_verilog experiments/power/betty_power_lease.v; synth -top betty_power_lease; check -assert"
echo 'PASS system elaboration and power lease synthesis'
