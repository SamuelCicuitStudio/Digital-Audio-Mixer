#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run in ISE's Linux environment. The vectors are generated separately on the PC.
set -eo pipefail
cd "$(dirname "$0")/.."
if ! command -v xst >/dev/null; then
    source "${ISE_SETTINGS:-/opt/Xilinx/14.7/ISE_DS/settings64.sh}"
fi
mkdir -p build
report=$(mktemp "$PWD/build/regression.XXXXXX")
echo "Regression log $report"
{
    status=0
    bash scripts/sim.sh isim || status=1
    for design in probe dsp foundations; do
        bash scripts/ise.sh "$design" || status=1
    done
    if [ "$status" = 0 ]; then echo 'PASS regression'; else echo 'FAIL regression'; fi
    exit "$status"
} 2>&1 | tee "$report"
