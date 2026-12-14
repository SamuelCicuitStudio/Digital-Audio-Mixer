# SPDX-License-Identifier: MIT
"""Extreme EQ transition: retain, clear after fade, or follow small verified steps."""

import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference_models"))
from floating_point.mono import Bell, edit_steps
from floating_point.strip import SCALE, preset

RATES = (48000, 96000, 192000)
MODES = ("unbounded_live", "reset_with_fade", "bounded_live")


def vectors(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "edits.txt").open("w", encoding="ascii", newline="\n") as out:
        for fs in RATES:
            pre = fs // 100
            for mode in MODES:
                old = Bell(18000, 15, 12)
                target = Bell(24, -15, 0.4)
                steps = (
                    list(edit_steps(fs, old, target))
                    if mode == "bounded_live"
                    else [target]
                )
                print(fs, pre, pre + 4 * len(steps) + fs // 50, len(steps), file=out)
                for point in [old, *steps]:
                    words = preset(
                        [point.row(fs)] + [[SCALE, 0, 0, 0, 0]] * 11, count=12
                    )
                    print(*(f"{w & 0xFFFFFFFF:08x}" for w in words), file=out)
                for i in range(pre + 4 * len(steps) + fs // 50):
                    print(
                        round(
                            0.06
                            * (1 << 23)
                            * math.sin(2 * math.pi * 17490 * i / fs + 0.17)
                        ),
                        file=out,
                    )


def report(folder, dest):
    lines = (folder / "edits.log").read_text().splitlines()
    tests = [s.split()[1:] for s in lines if s.startswith("EDIT ")]
    if (
        len(tests) != 9
        or "PASS edits cases=9" not in lines
        or any("FAIL" in s for s in lines)
    ):
        raise ValueError("incomplete edits")
    out = {}
    for index, items in enumerate(tests):
        fs, mode, commits, peak, rail, limited, pcm, samples = map(int, items)
        if fs != RATES[index // 3] or mode != index % 3 or (limited > 0) != (mode == 0):
            raise ValueError("expected transient or clamp")
        out.setdefault(fs, {})[MODES[mode]] = {
            "commits": commits,
            "peak_fs": round(peak / 2**27, 7),
            "output_rail_samples": rail,
            "limited": limited,
            "peak_pcm": pcm,
            "samples": samples,
        }
    result = {
        "scope": "Verilator mono strip, logical sample events. One active bell, 17.49 kHz sine at 0.06 FS. Output rail counts include either PCM rail. Peak from post-EQ tap. No analog or listening result.",
        "version": (folder / "version").read_text().strip(),
        "sha256": {
            f: d
            for d, f in [
                line.split() for line in (folder / "sources").read_text().splitlines()
            ]
        },
        "vectors_sha256": hashlib.sha256(
            (folder / "edits.txt").read_bytes()
        ).hexdigest(),
        "rates": out,
    }
    dest.write_text(json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        vectors(Path(sys.argv[1]))
    else:
        report(Path(sys.argv[1]), Path(sys.argv[2]))
