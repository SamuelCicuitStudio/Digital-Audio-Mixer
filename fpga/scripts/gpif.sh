#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/.."
rom=${1:-build/fx3-device/gpif/betty_gpif.mem}
if [[ ! -s "$rom" ]]; then
    echo "Build the FX3 SDK image first. Missing $rom" >&2
    exit 1
fi
mkdir -p build/fx3-gpif
iverilog -g2012 -s fx3_master_tb -o build/fx3-gpif/master.vvp \
    rtl/synchronization/frame_fifo.v rtl/audio_interfaces/fx3_pcm.v tests/fx3_master_tb.v
for rate in 48000 96000; do
    vvp build/fx3-gpif/master.vvp "+rom=$rom" "+rate=$rate" | tee "build/fx3-gpif/master-$rate.log"
    grep -q 'PASS GPIF master' "build/fx3-gpif/master-$rate.log"
done
