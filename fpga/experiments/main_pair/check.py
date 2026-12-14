# SPDX-License-Identifier: MIT
"""Compare a separate output pair against the fixed-point strip arithmetic."""

import hashlib
import json
import random
import runpy
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = Path(sys.argv[1])
sys.path.insert(0, str(ROOT / "tests/vectors"))
from mono import RATES, profile


def vectors():
    # Keep the mono reference under audit unchanged. Unmask its right input
    # only in the test copy, retaining the two independent filter histories.
    reference = (ROOT / "reference_models/fixed_point/strip.py").read_text()
    old = "dry = [left, 0 if self.n == 12 else right]"
    if reference.count(old) != 1:
        raise ValueError("Review reference input policy")
    path = WORK / "pair_reference.py"
    path.write_text(reference.replace(old, "dry = [left, right]"))
    model = runpy.run_path(str(path))["Strip"]
    rng = random.Random(0x425459)
    cfg = []
    inputs = []
    outputs = []
    for rate in RATES:
        words = profile(rate, 0)
        cfg.extend(f"{int(word) & 0xFFFFFFFF:08x}" for word in words)
        dsp = model(words)
        mix = 32
        compressed = 0
        for n in range(256):
            l, r = [rng.randrange(-8000000, 8000000) for _ in range(2)]
            if n < 32:
                r = 0
            elif n < 64:
                l = 0
            elif n < 96:
                r = -l
            elif n < 128:
                r = l
            bypass = 144 <= n < 192
            mix = max(0, mix - 1) if bypass else min(32, mix + 1)
            a, b, gain, clip, _, _ = dsp.apply(l, r, mix=mix)
            if (n < 32 and b != 0) or (mix == 0 and (a, b) != (l, r)):
                raise ValueError("reference isolation or bypass")
            compressed += gain < 32768
            inputs.append(f"{int(bypass):x}{l & 0xFFFFFF:06x}{r & 0xFFFFFF:06x}")
            outputs.append(
                f"{(int(clip) << 65) | (int(gain) << 48) | ((int(a) & 0xFFFFFF) << 24) | (int(b) & 0xFFFFFF):017x}"
            )
        if compressed < 1:
            raise ValueError("detector not exercised")
    return {"bank.hex": cfg, "input.hex": inputs, "expected.hex": outputs}


def validate():
    data = vectors()
    for name, rows in data.items():
        if (WORK / name).read_text().splitlines() != rows:
            raise ValueError(name)
    capture = (WORK / "pair.txt").read_bytes()
    if capture != (WORK / "icarus.txt").read_bytes():
        raise ValueError("traces differ")
    lines = capture.decode().splitlines()
    if len(lines) != 768:
        raise ValueError("length")
    latencies = set()
    for i, line in enumerate(lines):
        rate, index, latency, pcm = line.split()
        if (int(rate), int(index)) != divmod(i, 256) or int(pcm, 16) != int(
            data["expected.hex"][i], 16
        ):
            raise ValueError(i)
        latencies.add(int(latency))
    if len(latencies) != 1:
        raise ValueError("variable latency")
    latency = latencies.pop()
    if not 0 < latency < 651:
        raise ValueError(latency)
    for name in ["icarus", "verilator"]:
        log = (WORK / (name + ".log")).read_text()
        if "PASS 768" not in log or "ERROR" in log:
            raise ValueError(name)
    cells = json.loads((WORK / "pair.json").read_text())["modules"]["main_pair"][
        "cells"
    ]
    rtl = [
        ROOT / s
        for s in (ROOT / "simulation/mono.f").read_text().splitlines()
        if s.startswith("rtl/dsp/") and "meter_bank" not in s
    ]
    sources = (
        rtl
        + [HERE / s for s in ("main_pair.v", "tb_main_pair.v", "run.sh", "check.py")]
        + [
            ROOT / "tests/vectors/mono.py",
            ROOT / "reference_models/fixed_point/strip.py",
        ]
    )
    return {
        "scope": "Isolated two-sided output DSP candidate only. External scheduling, stereo routing, headroom, physical clocks and integration unverified.",
        "sources": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sources
        },
        "tools": (WORK / "versions.txt").read_text().splitlines(),
        "stereo_frames": len(lines),
        "trace_sha256": hashlib.sha256(capture).hexdigest(),
        "clocks_after_accept": latency,
        "serial_schedule_screen": [
            {
                "rate_hz": r,
                "minimum_period_clocks": 125000000 // r,
                "remaining_after_616_and_pair": 125000000 // r - 616 - latency,
            }
            for r in RATES
        ],
        "yosys_xc7_pair_only": dict(
            sorted(Counter(c["type"] for c in cells.values()).items())
        ),
    }


if __name__ == "__main__":
    if len(sys.argv) == 2:
        WORK.mkdir(parents=True, exist_ok=True)
        for name, rows in vectors().items():
            (WORK / name).write_text("\n".join(rows) + "\n", newline="\n")
    else:
        result = validate()
        Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n", newline="\n")
        print("PASS", result["clocks_after_accept"], result["yosys_xc7_pair_only"])
