#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Opt-in multi-CPU run for the integrated design. Leave the one-CPU flow intact.
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
if [[ $# != 1 || ! "$1" =~ ^[234]$ ]]; then
    echo "usage: bash scripts/ise_parallel.sh 2|3|4" >&2
    exit 2
fi
online=$(getconf _NPROCESSORS_ONLN)
if [[ ! "$online" =~ ^[0-9]+$ ]] || ((online < $1)); then
    echo "Requested $1 threads but this guest reports $online CPUs online." >&2
    exit 2
fi
readonly par_threads="$1"
echo "ISE online CPUs $online, MAP 2, PAR $par_threads"
# These wrappers are local to this Bash process. 'command' calls the ISE tool.
map() {
    printf 'online=%s\nmap=2\npar=%s\n' "$online" "$par_threads" >parallel.txt
    sha256sum "$root/scripts/ise_parallel.sh" | cut -c1-64 >parallel.sha256
    command map -mt 2 "$@"
}
par() {
    command par -mt "$par_threads" "$@"
}
# Both scripts live in scripts/ and use the same private mktemp build directory.
source "$root/scripts/ise.sh" system
