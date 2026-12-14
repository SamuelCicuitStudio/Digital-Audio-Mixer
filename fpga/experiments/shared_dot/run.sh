#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Source the regular ISE environment for isim and xst. No GUI.
set -eo pipefail
cd "$(dirname "$0")/../.."
source_dir=experiments/shared_dot
files=(rtl/dsp/arithmetic/round_sat.v rtl/dsp/arithmetic/mix_mac.v "$source_dir/shared_dot.v")
mkdir -p build
work=$(mktemp -d "$PWD/build/dot.XXXXXX")
echo "Arithmetic probe $1 in $work"
cd "$work"
for f in "${files[@]}"; do
    printf 'verilog work "../../%s"\n' "$f" >> design.prj
done
if [ "$1" = xst ]; then
    cat > design.xst <<EOF
run
-ifn design.prj
-ifmt mixed
-ofn design
-ofmt NGC
-p xc7a200t-2-fbg484
-top shared_dot
-iobuf no
-opt_mode Speed
-opt_level 1
-use_dsp48 auto
EOF
    xst -ifn design.xst -ofn design.syr > xst.log 2>&1
    grep -E 'Number of (Slice LUTs|Slice Registers|DSP48E1s|errors|warnings)|Minimum period:' design.syr
    echo "PASS XST"
    exit 0
fi
cp ../dot.hex .
test="../../$source_dir/tb_shared_dot.v"
case "$1" in
    isim)
        printf 'verilog work "%s"\n' "$test" >>design.prj
        printf 'run all\nquit\n' >run.tcl
        fuse -prj design.prj -o tb_shared_dot work.tb_shared_dot >compile.log 2>&1
        ./tb_shared_dot -tclbatch run.tcl >dot.log 2>&1 ;;
    iverilog)
        iverilog -g2001 -Wall -s tb_shared_dot -o tb_shared_dot "../../${files[0]}" "../../${files[1]}" "../../${files[2]}" "$test" >compile.log 2>&1
        vvp tb_shared_dot >dot.log 2>&1 ;;
    *) echo "Expected isim, iverilog or xst" >&2; exit 2;;
esac
if grep -Eq 'FAIL|^ERROR:|^FATAL:' dot.log; then tail -n 8 dot.log; exit 1; fi
grep '^PASS shared_dot ' dot.log
