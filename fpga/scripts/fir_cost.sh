#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Standalone XST only. Exclude pads to cost the internal packed coefficient bus.
set -eo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
work=$(mktemp -d "$PWD/build/taps.XXXXXX")
echo "FIR synthesis in $work"
for taps in 3 8 16; do
    mkdir "$work/$taps"
    cd "$work/$taps"
    for file in arithmetic/round_sat filters/filter_dot filters/stream_fir; do
        printf 'verilog work "../../../rtl/dsp/%s.v"\n' "$file" >> design.prj
    done
    cat > design.xst <<EOF
run
-ifn design.prj
-ifmt mixed
-ofn design
-ofmt NGC
-p xc7a200t-2-fbg484
-top stream_fir
-generics {TAPS=$taps}
-iobuf no
-opt_mode Speed
-opt_level 1
-use_dsp48 auto
EOF
    xst -ifn design.xst -ofn design.syr > xst.log 2>&1 || { tail -n 20 xst.log; exit 1; }
    grep -Eq "TAPS[[:space:]]*=[[:space:]]*$taps([^0-9]|$)" design.syr
    echo "TAPS=$taps"
    grep -E 'Number of (Slice LUTs|Slice Registers|DSP48E1s|RAMB|errors|warnings)' design.syr
done
echo "PASS FIR synthesis sweep"
