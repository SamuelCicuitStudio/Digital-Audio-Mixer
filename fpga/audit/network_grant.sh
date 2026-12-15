#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run from a full checkout with the W reference available in Git.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
base=06087d49f23e81b50af06e9ade1f926a68b6a16cba7b24b4fa02664507322a10
for rev in W X; do
    d="$out/$rev"
    mkdir "$d"
    grep '^rtl/' simulation/duplex.f >"$d/files.f"
    printf '%s\n' audit/network_grant.v >>"$d/files.f"
    python3 audit/network_grant.py "$d"
    while read -r file; do
        mkdir -p "$d/$(dirname "$file")"
        if [[ $rev == W && $file == rtl/* ]]; then
            git show "$base:fpga/$file" >"$d/$file"
        else
            cp "$file" "$d/$file"
        fi
    done <"$d/files.f"
    (
        cd "$d"
        sha256sum $(cat files.f) >sources
        iverilog -V >iv.version 2>&1
        verilator --version >vl.version
        iverilog -g2001 -Wall -s tb_network_grant -o bench -f files.f
        obj=$(mktemp -d "${TMPDIR:-/tmp}/betty-grant.XXXXXX")
        echo "$obj" >obj
        verilator --binary --timing --language 1364-2001 --top-module tb_network_grant \
            -Wno-fatal -j 1 --Mdir "$obj" -f files.f >vl-compile.log 2>&1
        "$obj/Vtb_network_grant" >vl.log
        if [[ ${2:-} != --verilator-only ]]; then vvp bench >iv.log; fi
        sha256sum -c --quiet sources
    )
done
python3 audit/network_grant.py "$out/W" "$out/X" "$out/report.json" "${@:2}"
