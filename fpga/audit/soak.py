# SPDX-License-Identifier: MIT
"""Expand the verified six-box fixture for sustained streaming and scene churn."""

import hashlib
import json
import random
import sys
from pathlib import Path

from line_vectors import ethernet, pattern

N = 8192


def expand(out):
    source = Path("audit/full_line.v").read_text()
    # Preserve all data, grant, error, timing and meter checks. Vary the
    # opposing pair weights and repeat the polarity change both ways.
    for original, replacement in [
        ("packets[0:83447]", f"packets[0:{366 * N - 1}]"),
        ("reg [7:0] arp", f"reg [15:0] weights[0:{N // 32 - 1}];\n    reg [7:0] arp"),
        (
            '$readmemh("line.hex",packets);',
            '$readmemh("line.hex",packets);\n        $readmemh("weights.hex",weights);',
        ),
        ("n<76", f"n<{N}"),
        ("(rate*76+n)*366", "n*366"),
        ("n==26", "n%32==26"),
        ("addr=2; word=28;", "addr=2; word=n+2;"),
        ("addr=3; word=2;", "addr=3; word=(n/32+2)%256;"),
        ("n==32", "n>=32 && n%32==0"),
        (
            "word=job(t-3,1);",
            """word=job(t-3,(n/32)%2==0);
                                if(t<75)word[17:0]=t%2==1 ? weights[n/32] : 262144-weights[n/32];""",
        ),
        (
            "step=n<28 ? 0 : n>43 ? 16 : n-27;",
            """step=n<28 ? 0 : 1+(n-28)%32;
                    if(step>16)step=16;
                    if(n>=28 && ((n-28)/32)%2==1)step=16-step;""",
        ),
        ("frames=76 checked=312", f"frames={N} checked={6 * (N - 24)}"),
        ("checks!=rounds*312", f"checks!=rounds*{6 * (N - 24)}"),
        ("PASS full_line", "PASS soak"),
    ]:
        if source.count(original) != 1:
            raise ValueError(original)
        source = source.replace(original, replacement)
    (out / "tb_soak.v").write_text(source, encoding="ascii", newline="\n")
    rng = random.Random(0xB377)
    weights = [rng.randint(1, 32767) for _ in range(N // 32)]
    (out / "weights.hex").write_text(
        "".join(f"{w:04x}\n" for w in weights), encoding="ascii", newline="\n"
    )
    packets = b"".join(ethernet(pattern(2, n + 1, 192000, 72)) for n in range(N))
    if len(packets) != 366 * N:
        raise ValueError("length changed")
    (out / "line.hex").write_text(
        packets.hex("\n") + "\n", encoding="ascii", newline="\n"
    )


def export(out, dest):
    log = (out / "run.log").read_text().splitlines()
    done = f"PASS soak rounds=1 checks={6 * (N - 24)}"
    expected = f"LINE rate=192000 pc=2 frames={N} checked={6 * (N - 24)} peak=616"
    if expected not in log or done not in log or any("FAIL" in s for s in log):
        raise ValueError("run")
    checks = {}
    for line in (out / "sources").read_text().splitlines():
        digest, f = line.split()
        if digest != hashlib.sha256(Path(f).read_bytes()).hexdigest():
            raise ValueError(f)
        checks[f] = digest
    for f in ("tb_soak.v", "line.hex", "weights.hex", "system.cfg", "system.arp"):
        checks[f] = hashlib.sha256((out / f).read_bytes()).hexdigest()
    result = {
        "simulator": (out / "version").read_text().strip(),
        "traces": [expected, done],
        "frames": N,
        "boxes": 6,
        "input_strip_jobs": 6 * 12 * N,
        "network_audio_frames_each_way": N,
        "last_frame": N - 1,
        "route_uploads_after_boot": len(range(26, N, 32)),
        "strip_uploads_after_boot": len(range(32, N, 32)),
        "scope": "Sustained sample-level RTL. Ideal links and clocks, no physical soak. Six-box grant on slot 2. Expected mix and diagnostics checked from frame 24. The last fade is still in progress at stop.",
        "sha256": checks,
    }
    dest.write_text(json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n")
    print(done)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        expand(Path(sys.argv[1]))
    else:
        export(Path(sys.argv[1]), Path(sys.argv[2]))
