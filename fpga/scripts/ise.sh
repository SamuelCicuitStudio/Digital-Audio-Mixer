#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Source ISE_DS/settings64.sh before invoking this script.
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
case "${1:-}" in
    probe) top=betty_probe; files=(rtl/top/betty_probe.v) ;;
    dsp) top=betty_dsp_probe; files=(rtl/dsp/arithmetic/*.v rtl/top/betty_dsp_probe.v) ;;
    foundations) top=betty_foundations
        files=(rtl/dsp/arithmetic/*.v rtl/dsp/filters/*.v rtl/dsp/analysis/*.v rtl/top/betty_foundations.v) ;;
    strip) top=betty_strip
        files=(rtl/dsp/arithmetic/round_sat.v rtl/dsp/filters/filter_dot.v rtl/dsp/filters/strip_eq.v
               rtl/dsp/dynamics/*.v rtl/dsp/analysis/peak_rms.v rtl/top/betty_strip.v) ;;
    system) top=betty_system; files=()
        while read -r file; do
            case "$file" in rtl/*) files+=("$file");; esac
        done < simulation/system.f ;;
    *) echo "usage: bash scripts/ise.sh probe|dsp|foundations|strip|system" >&2; exit 2 ;;
esac
part=xc7a200t-2-fbg484
mkdir -p build
work=$(mktemp -d "$root/build/$1.XXXXXX")
echo "ISE $part $top in $work"
for file in "${files[@]}"; do
    printf 'verilog work "../../%s"\n' "$file" >> "$work/design.prj"
done
cd "$work"
cat > design.xst <<EOF
run
-ifn design.prj
-ifmt mixed
-ofn design
-ofmt NGC
-p $part
-top $top
-opt_mode Speed
-opt_level 1
-use_dsp48 auto
EOF
stage() {
    local tool=$1
    echo "Running $tool"
    "$@" > "$tool.log" 2>&1 || { tail -n 40 "$tool.log"; exit 1; }
}
stage xst -ifn design.xst -ofn design.syr
constraint=probe
if [ "$1" = system ]; then constraint=system; fi
stage ngdbuild -p "$part" -uc "../../constraints/ise/$constraint.ucf" design.ngc design.ngd
map_options=()
trace_options=()
if [ "$1" = system ]; then
    # Permit placement-driven replication on high-fanout control paths.
    # Retain constraint-interaction diagnostics alongside the path report.
    map_options=(-register_duplication on)
    trace_options=(-tsi interactions.tsi)
fi
stage map -p "$part" -w -ol high "${map_options[@]}" -o mapped.ncd design.ngd design.pcf
sha256sum mapped.ncd design.pcf >map.sha256
stage par -w -ol high mapped.ncd routed.ncd design.pcf
# A stopped PAR can leave the initial copy of mapped.ncd and return zero.
if [ ! -s routed.ncd ] || ! grep -Fq 'All signals are completely routed.' routed.par; then
    echo "Routing incomplete. Retain the MAP files and do not analyze this NCD." >&2
    exit 1
fi
stage trce -v 10 -u 10 "${trace_options[@]}" routed.ncd design.pcf -o timing.twr
if ! grep -q '^Analysis completed' timing.twr; then
    echo "Timing report incomplete" >&2
    exit 1
fi
grep -iE 'TS_core_clk|Timing errors|Minimum period|Slack:|unconstrained paths|constraints were met' timing.twr | sed -n '1,12p'
grep -iE 'Slice Register|Slice LUT|DSP48|bonded IOB' mapped.mrp | sed -n '1,8p'
grep -qi 'TS_core_clk' timing.twr && grep -qi 'All constraints were met' timing.twr &&
    grep -Eq '^Timing errors:[[:space:]]+0([[:space:]]|$)' timing.twr || {
    echo "Review clock constraints and timing.twr" >&2
    exit 1
}
echo "PASS implementation $top (internal period constraint only)"
