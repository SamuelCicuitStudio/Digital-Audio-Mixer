#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Generate vectors on the Python host first. No Python is required in the ISE VM.
set -eo pipefail
cd "$(dirname "$0")/.."
engine=${1:-isim}
case "$engine" in isim|iverilog) ;; *) echo "expected isim or iverilog" >&2; exit 2;; esac
mkdir -p build
work=$(mktemp -d "$PWD/build/$engine.XXXXXX")
echo "Simulation in $work"
cd "$work"
trap 'echo "FAIL $engine $test" | tee -a status.txt' ERR
test=vectors
cp ../vectors/{count.vh,vectors.hex,vectors.json,phase1.vh,phase1.json,lane.hex,filters.hex,meter.hex,decay.hex} .
printf 'run all\nquit\n' > run.tcl
for test in probe round_sat arithmetic mac_width filters fir_limits meter foundations decay; do
    case "$test" in
        mac_width) files=(../../rtl/dsp/arithmetic/mix_mac.v ../../simulation/unit/tb_mac_width.v) ;;
        decay) files=(../../rtl/dsp/arithmetic/round_sat.v ../../rtl/dsp/filters/*.v ../../simulation/unit/tb_decay.v) ;;
        fir_limits) files=(../../rtl/dsp/arithmetic/round_sat.v ../../rtl/dsp/filters/*.v ../../simulation/unit/tb_fir_limits.v) ;;
        filters) files=(../../rtl/dsp/arithmetic/round_sat.v ../../rtl/dsp/filters/*.v ../../simulation/unit/tb_filters.v) ;;
        meter) files=(../../rtl/dsp/analysis/peak_rms.v ../../simulation/unit/tb_meter.v) ;;
        foundations) files=(../../rtl/dsp/arithmetic/*.v ../../rtl/dsp/filters/*.v ../../rtl/dsp/analysis/*.v
            ../../rtl/top/betty_foundations.v ../../simulation/integration/tb_foundations.v) ;;
        probe) files=(../../rtl/top/betty_probe.v ../../simulation/unit/tb_probe.v) ;;
        round_sat) files=(../../rtl/dsp/arithmetic/round_sat.v ../../simulation/unit/tb_round_sat.v) ;;
        arithmetic) files=(../../rtl/dsp/arithmetic/*.v ../../rtl/top/betty_dsp_probe.v ../../simulation/integration/tb_arithmetic.v) ;;
    esac
    top=tb_$test
    echo "Building $top"
    if [ "$engine" = isim ]; then
        printf 'verilog work "%s"\n' "${files[@]}" > "$test.prj"
        fuse -prj "$test.prj" -i . -o "$top" "work.$top" > "$test.compile" 2>&1
        "./$top" -tclbatch run.tcl > "$test.log" 2>&1
    else
        iverilog -g2001 -Wall -s "$top" -o "$top" "${files[@]}" > "$test.compile" 2>&1
        vvp "$top" > "$test.log" 2>&1
    fi
    # Some ISE installs report the missing full licence before starting ISim Lite.
    if grep -q '^This is a Lite version of ISim' "$test.log"; then
        echo "ISim Lite" | tee -a status.txt
        sed -n '/^This is a Lite version of ISim/,$p' "$test.log" > "$test.runtime"
    else
        cp "$test.log" "$test.runtime"
    fi
    if grep -Eq 'FAIL|^ERROR:|^FATAL:' "$test.runtime"; then
        cat "$test.log"
        false
    fi
    grep "^PASS $test " "$test.runtime" | tee -a status.txt
done
echo "PASS $engine" | tee -a status.txt
