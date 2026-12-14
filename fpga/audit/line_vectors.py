# SPDX-License-Identifier: MIT
"""Wire-format stimuli, one sample ahead of each simulated tick."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference_models"))
from ethernet import ethernet
from pc_peer import pattern


def make():
    raw = b"".join(
        ethernet(pattern(2, n + 1, fs, 72))
        for fs in (48000, 96000, 192000)
        for n in range(76)
    )
    if len(raw) != 83448:
        raise ValueError("unexpected frame length")
    Path("line.hex").write_text(raw.hex("\n") + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    make()
