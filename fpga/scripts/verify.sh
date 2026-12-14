#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Each integration bench has a root-relative list of sources and optional vectors.
set -eo pipefail
cd "$(dirname "$0")/.."
engine=$1
shift
case "$engine" in isim|iverilog) ;; *) exit 2;; esac
[ $# -gt 0 ] || exit 2
mkdir -p build
root=$PWD
work=$(mktemp -d "$root/build/$engine.XXXXXX")
echo "Verification in $work"
cd "$work"
trap 'echo "FAIL $engine $test" | tee -a status.txt' ERR
for test in "$@"; do
    files=()
    while read -r file; do
        if [ -n "$file" ]; then files+=("../../$file"); fi
    done < "../../simulation/$test.f"
    for file in ../vectors/"$test".*; do
        if [ -f "$file" ]; then cp "$file" .; fi
    done
    top=tb_$test
    echo "Building $top"
    if [ "$engine" = isim ]; then
        printf 'verilog work "%s"\n' "${files[@]}" > "$test.prj"
        printf 'run all\nquit\n' > run.tcl
        fuse -prj "$test.prj" -i . -o "$top" "work.$top" > "$test.compile" 2>&1
        "./$top" -tclbatch run.tcl > "$test.log" 2>&1
    else
        iverilog -g2001 -Wall -s "$top" -o "$top" "${files[@]}" > "$test.compile" 2>&1
        vvp "$top" > "$test.log" 2>&1
    fi
    if grep -Eq 'FAIL|^ERROR:|^FATAL:' "$test.log"; then
        tail -n 8 "$test.log"
        false
    fi
    grep "^PASS $test " "$test.log" | tee -a status.txt
done
echo "PASS $engine" | tee -a status.txt
