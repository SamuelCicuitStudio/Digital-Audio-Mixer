# SPDX-License-Identifier: MIT
"""Verify archived simulator input identities with Git's raw, unconverted blobs."""

import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

# Frozen at the beginning of the two verification runs. The offline
# admission checker and its own unit test predate one intervening change.
SNAPSHOTS = {
    "I": ("961d8b9", {}),
    "T": (
        "8461e05",
        {
            "reference_models/control.py": "4201bbf",
            "tests/regression/test_control.py": "4201bbf",
        },
    ),
}


def verify(tag, source):
    rev, overrides = SNAPSHOTS[tag]
    record = json.loads(source.read_bytes())
    hashes = record["sha256"]
    if (
        record["bench_count"] != 34
        or record["simulators"] != ["ISE 14.7 ISim", "Icarus Verilog"]
        or not set(overrides) <= hashes.keys()
    ):
        raise ValueError("missing results or input")
    refs = [f"{overrides.get(f, rev)}:fpga/{f}" for f in hashes]
    data = subprocess.run(
        ["git", "cat-file", "--batch"],
        input=("\n".join(refs) + "\n").encode(),
        capture_output=True,
        check=True,
    )
    blobs = io.BytesIO(data.stdout)
    for file, expected in hashes.items():
        head = blobs.readline().split()
        if len(head) != 3 or head[1] != b"blob":
            raise ValueError(f"missing Git history for {file}")
        received = blobs.read(int(head[2]))
        if blobs.read(1) != b"\n" or hashlib.sha256(received).hexdigest() != expected:
            raise ValueError("revision mismatch " + file)
    if tag == "T":
        earlier = json.loads(Path("reports/audit/regression-T.json").read_bytes())
        if any(
            earlier[k] != record[k]
            for k in ("foundations", "other", "traces", "bench_count")
        ):
            raise ValueError("independent comparison disagrees")
        for name, digest in earlier["sha256"].items():
            if name.endswith((".v", ".f")) and hashes.get(name) != digest:
                raise ValueError("design mismatch " + name)
        for name, digest in hashes.items():
            if name.endswith((".v", ".f")) and earlier["sha256"].get(name) != digest:
                raise ValueError("missing design input " + name)
    print(
        tag,
        len(hashes),
        "digests,",
        len(overrides),
        "earlier offline files,",
        len(record["traces"]),
        "traces",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", choices=SNAPSHOTS)
    cli.add_argument("paired", type=Path)
    a = cli.parse_args()
    verify(a.checkpoint, a.paired)
