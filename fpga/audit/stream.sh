#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
mkdir -p build
out=$(mktemp -d build/stream.XXXXXX)
iverilog -g2001 -Wall -s tb_stream_path -o "$out/test" rtl/core/crc32_byte.v rtl/betty_link/{protocol/link_codec,forwarding/link_path}.v audit/stream_path.v
vvp "$out/test" | tee "$out/result"
grep -q '^PASS stream ' "$out/result"
out=$(mktemp -d build/queue.XXXXXX)
iverilog -g2001 -Wall -s tb_stream_queue -o "$out/test" rtl/ethernet/playout.v audit/stream_queue.v
vvp "$out/test" | tee "$out/result"
grep -q '^PASS stream_queue ' "$out/result"
out=$(mktemp -d build/grant-stream.XXXXXX)
python3 audit/network_grant.py "$out"
grep '^rtl/' simulation/duplex.f >"$out/files.f"
verilator --binary --timing --language 1364-2001 --top-module tb_network_grant \
    -GSTREAM=1 -Wno-fatal -j 1 --Mdir "$PWD/$out/obj" -f "$out/files.f" \
    audit/network_grant.v >"$out/compile.log" 2>&1 || { tail "$out/compile.log"; exit 1; }
(cd "$out" && obj/Vtb_network_grant >vl.log)
python3 - "$out/vl.log" <<'PY'
import sys
from pathlib import Path
from audit.network_grant import check
print(check(Path(sys.argv[1]).read_text(), False))
PY
