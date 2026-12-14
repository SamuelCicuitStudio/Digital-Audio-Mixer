# SPDX-License-Identifier: MIT
"""Corrupt only scratch copies of otherwise valid scene reports."""

import shutil
import sys
import tempfile
from pathlib import Path

from scene_commit import read


def exercise(src):
    read(src)
    original = (src / "run.log").read_text()
    first = original.splitlines(keepends=True)[0]
    if not first.startswith("ACK mask=0 unit=0 "):
        raise ValueError("unexpected fixture")
    edits = {
        "missing": original[len(first) :],
        "duplicate": first + original,
        "generation": original.replace("status=01fff003", "status=02fff003", 1),
        "pending": original.replace("status=01fff003", "status=01fff007", 1),
        "miss": original.replace("misses=00000000", "misses=00000001", 1),
        "time": original.replace("sample=00000010", "sample=0000000f", 1),
        "truncated": original.split("PASS scene")[0],
    }
    with tempfile.TemporaryDirectory() as name:
        scratch = Path(name)
        for file in ("sources", "system.cfg", "commands.hex", "version"):
            shutil.copyfile(src / file, scratch / file)
        for kind, text in edits.items():
            (scratch / "run.log").write_text(text, encoding="ascii", newline="\n")
            try:
                read(scratch)
            except ValueError:
                print("Rejected", kind)
            else:
                raise ValueError(f"accepted {kind} change")


if __name__ == "__main__":
    exercise(Path(sys.argv[1]))
