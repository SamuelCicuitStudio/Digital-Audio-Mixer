# SPDX-License-Identifier: MIT
"""Create known tones or validate the isolated, same-clock sample observer."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[1]
WORK = Path(sys.argv[1])
RATES = (48000, 96000, 192000)


def samples(rate):
    # Two exact FFT-bin frequencies with different levels and phases.
    t = np.arange(1024 * (rate // 48000)) * (2 * np.pi / rate)
    return np.rint((0.5 * np.sin(t * 1500) + 0.125 * np.cos(t * 6000)) * 2**23).astype(
        int
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate():
    lines = []
    logs = []
    for simulator in ("icarus", "verilator"):
        run = WORK / simulator
        log = (run / "run.log").read_text()
        passed = "PASS lanes=50 invalid=14 preempt=1 stalls=63 pcm=7168"
        if log.count(passed) != 1 or "ERROR" in log or "FAILED" in log:
            raise ValueError(simulator)
        logs.append(passed)
        capture = run / "capture.txt"
        trace = capture.read_text().splitlines()
        if lines and trace != lines:
            raise ValueError("simulators differ")
        lines = trace
    if len(lines) != 7168:
        raise ValueError("trace length")
    results = []
    for rate in RATES:
        expected = samples(rate)
        n = len(expected)
        pcm = []
        for i, line in enumerate(lines[:n]):
            tag, lane, word = (int(x, 16) for x in line.split())
            if (tag, lane) != ((0xFFFFFF80 + i) & 0xFFFFFFFF, 12):
                raise ValueError("tag or source")
            pcm.append(word if word < 2**23 else word - 2**24)
        lines = lines[n:]
        np.testing.assert_array_equal(pcm, expected)
        w = np.hanning(n + 1)[:-1]
        mag = abs(np.fft.rfft(np.array(pcm) * w / 2**23)) * 2 / w.sum()
        peaks = [
            i
            for i in range(1, len(mag) - 1)
            if mag[i] > mag[i - 1] and mag[i] > mag[i + 1] and mag[i] > 1e-4
        ]
        tones = {
            int(i * rate / n): round(float(20 * np.log10(mag[i])), 5) for i in peaks
        }
        if set(tones) != {1500, 6000}:
            raise ValueError(tones)
        np.testing.assert_allclose(
            list(tones.values()), [-6.0206, -18.0618], atol=0.0001
        )
        results.append(
            {
                "rate_hz": rate,
                "samples": n,
                "spacing_clocks": 125000000 // rate,
                "bin_hz": rate / n,
                "tone_dbfs": tones,
            }
        )
    cells = json.loads((WORK / "tap.json").read_text())["modules"]["selected_tap"][
        "cells"
    ]
    counts = Counter(cell["type"] for cell in cells.values())
    if any(c.startswith(("DSP", "RAMB")) for c in counts):
        raise ValueError("unexpected resources")
    sources = [
        SRC / x for x in ("selected_tap.v", "tb_selected_tap.v", "run.sh", "check.py")
    ]
    sources.append(ROOT / "rtl/dsp/analysis/meter_bank.v")
    return {
        "scope": "Isolated observer with real meter scan in simulation. FFT in Python. No export interface, CDC, placement, clock or hardware claim.",
        "sources": {p.relative_to(ROOT).as_posix(): digest(p) for p in sources},
        "tools": (WORK / "versions.txt").read_text().splitlines()
        + ["NumPy " + np.__version__],
        "simulators": dict(zip(("icarus", "verilator"), logs, strict=True)),
        "capture_sha256": digest(capture),
        "periodic_hann": results,
        "yosys_xc7_observer_only": dict(sorted(counts.items())),
    }


if __name__ == "__main__":
    if len(sys.argv) == 2:
        WORK.mkdir(parents=True, exist_ok=True)
        (WORK / "tone.hex").write_text(
            "".join(f"{int(x) & 0xFFFFFF:06x}\n" for r in RATES for x in samples(r)),
            newline="\n",
        )
    else:
        evidence = validate()
        Path(sys.argv[2]).write_text(
            json.dumps(evidence, indent=2) + "\n", newline="\n"
        )
        print("PASS", evidence["yosys_xc7_observer_only"])
