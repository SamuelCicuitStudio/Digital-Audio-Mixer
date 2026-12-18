#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compare both strip_bank specializations, including invalid transactions.
set -euo pipefail
cd "$(dirname "$0")/.."
old=${1:-build/vivado/adreg4/inputs}/rtl/dsp/dynamics/strip_bank.v
src=rtl/dsp/dynamics/strip_bank.v
hash=$(awk -F'"' -v file="$src" '$2==file {print $4}' reports/audit/regression-AD.json)
echo "$hash  $old" | sha256sum --check --quiet
for mode in 0 1; do
    yosys -Q -p "
        read_verilog $old
        chparam -set MONO $mode strip_bank
        rename strip_bank gold
        read_verilog $src
        chparam -set MONO $mode strip_bank
        rename strip_bank gate
        proc; opt_clean
        equiv_make gold gate check
        hierarchy -top check
        equiv_simple -short
        equiv_induct -seq 1
        equiv_status -assert
    "
done
