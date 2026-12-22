#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run one simulator at a time. No GUI, synthesis, implementation or BitGen.
set -eo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in isim|iverilog) ;; *) echo "expected isim or iverilog"; exit 2 ;; esac
bash scripts/sim.sh "$1"
tests=()
for file in simulation/*.f; do
    name=${file##*/}
    tests+=("${name%.f}")
done
bash scripts/verify.sh "$1" "${tests[@]}"
if [[ $1 == iverilog ]]; then
    bash scripts/rgmii.sh
fi
echo "PASS all $1"
