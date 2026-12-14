# SPDX-License-Identifier: MIT
"""Verify the parallel Main observation against the system and pair oracles."""

import hashlib
import json
import sys
from pathlib import Path

from check import HERE, ROOT, WORK, vectors


def signed(x):
    x &= (1 << 24) - 1
    return x - (1 << 24) if x >= (1 << 23) else x


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    if vectors()["bank.hex"] != (WORK / "bank.hex").read_text().splitlines():
        raise ValueError("pair preset mismatch")
    import runpy

    from mono import RATES, profile

    strip = runpy.run_path(str(WORK / "pair_reference.py"))["Strip"]
    words = [int(s, 16) for s in (WORK / "system.dac").read_text().splitlines()]
    if len(words) != 20:
        raise ValueError("system input length")
    traces = []
    for tool in ("iv", "vl"):
        text = (WORK / f"pipeline-{tool}.log").read_text()
        if (
            "ERROR" in text
            or "FAIL" in text
            or text.count("PASS system frames=60 ") != 1
        ):
            raise ValueError(tool)
        traces.append(
            [
                s
                for s in text.splitlines()
                if s.startswith(("SYSTEM ", "RESULT ", "PUBLISH ", "INHIBIT ", "PASS "))
            ]
        )
    if traces[0] != traces[1]:
        raise ValueError("simulators disagree")
    expected = []
    for rate, fs in enumerate(RATES):
        model = strip(profile(fs, 0))
        prior = 0
        for index, value in enumerate(words[:-1]):
            if index:
                expected.append(f"PUBLISH {rate} {index + 1} {prior:012x}")
            a, b, g, clip, *_ = model.apply(signed(value >> 288), signed(value >> 312))
            left = a & 0xFFFFFF
            right = b & 0xFFFFFF
            expected.append(
                f"RESULT {rate} {index} 200 {left:06x} {right:06x} {g:05x} {clip}"
            )
            prior = (right << 24) | left
        period = 125000000 // fs
        expected.append(
            f"SYSTEM rate={fs} slots={period} peak=616 margin={period - 616}"
        )
        expected.append(f"INHIBIT {rate} 000000000000")
    for raw, want in zip(traces[0][:-1], expected, strict=True):
        if raw != want:
            raise ValueError((raw, want))
    files = [
        ROOT / p for p in (ROOT / "simulation/system.f").read_text().splitlines() if p
    ]
    files.extend(
        HERE / n
        for n in (
            "pipeline.py",
            "pipeline.sh",
            "tb_main_pipeline.v",
            "main_pair.v",
            "check.py",
        )
    )
    return {
        "scope": "Test-only observer on the integrated system simulation. Parallel output compared before DAC serialization. No change to production wiring or hardware timing claim.",
        "sources": {p.relative_to(ROOT).as_posix(): digest(p) for p in files},
        "vectors": {
            p.name: digest(p)
            for p in [
                WORK / name
                for name in (
                    "bank.hex",
                    "system.dac",
                    "system.arp",
                    "system.net",
                    "system.cfg",
                )
            ]
        },
        "trace_sha256": hashlib.sha256(
            ("\n".join(traces[0]) + "\n").encode()
        ).hexdigest(),
        "simulators": ["Icarus", "Verilator"],
        "clock_target_hz": 125000000,
        "rates_hz": list(RATES),
        "original_frames": 60,
        "observed_pairs": 57,
        "delayed_publications": 54,
        "mute_checks": 3,
        "peak_clocks": 616,
        "pair_staged_after_clocks": 200,
        "extra_sample_periods": 1,
    }


if __name__ == "__main__":
    result = verify()
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n", newline="\n")
    print("PASS", result["trace_sha256"])
