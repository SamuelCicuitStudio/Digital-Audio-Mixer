# SPDX-License-Identifier: MIT
"""Generate full-scene writes and compare actual 0100/0101 mixer snapshots."""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from control import ROWS, compile_line
from fixed_point.fabric import checksum
from scene_session import Report, SceneSession

BASE = 0xFFFFFFFC
TARGET = BASE + 5
MASKS = dict.fromkeys(range(6), 4095)


def scene(sign):
    rows = {name: [] for name in ROWS}
    rows["Main L"] = [(0, 1 / 16), (0, -1 / 16)] * 36 + [(0, sign)]
    return dict.fromkeys(MASKS, rows)


def release():
    session = SceneSession(
        epoch=7,
        generation=1,
        settled_frame=BASE,
        active=scene(1),
        masks=MASKS,
        gateway=2,
        rate=192000,
        commit_lead=2,
    )
    stage, _ = session.stage(scene(-1), now=BASE, target=TARGET)
    commit = session.release(stage, now=BASE + 1)
    jobs = [s.writes + c.writes for s, c in zip(stage, commit, strict=True)]
    if len(set(jobs)) != 1 or len(jobs) != 6:
        raise ValueError("need the same new scene on all boxes")
    return session, jobs[0]


def commands():
    graphs, _ = compile_line(MASKS, 2, scene(1), rate=192000)
    words = graphs[0].words
    initial = [
        (2, BASE),
        (3, 1),
        (0x900, 0),
        *((0x901, w) for w in words),
        (0x902, checksum(words)),
    ]
    _, change = release()
    if len(initial) != 90 or len(change) != 90 or change[0] != (2, 1):
        raise ValueError("wrong layout or target did not wrap")
    return "".join(f"{a:04x}{d:08x}\n" for a, d in [*initial, *change])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(folder):
    sources = {
        p: h
        for h, p in (
            line.split() for line in (folder / "sources").read_text().splitlines()
        )
    }
    rtl = {
        p
        for p in Path("simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    }
    expected = rtl | {
        "simulation/system.f",
        "build/vectors/system.cfg",
        "reference_models/control.py",
        "reference_models/scene_session.py",
        "reference_models/fixed_point/fabric.py",
        "audit/scene_commit.v",
        "audit/scene_commit.py",
        "audit/scene_commit.sh",
    }
    if (
        expected != sources.keys()
        or any(sha(Path(p)) != h for p, h in sources.items())
        or sha(folder / "system.cfg") != sources["build/vectors/system.cfg"]
        or (folder / "commands.hex").read_text() != commands()
    ):
        raise ValueError("changed command stream, source or configuration")
    log = (folder / "run.log").read_text()
    if log.count("PASS scene masks=64 reports=384 checks=8448\n") != 1 or "FAIL" in log:
        raise ValueError("incomplete scene check")
    reports = {i: [] for i in range(64)}
    for line in log.splitlines():
        if line.startswith("ACK "):
            m = re.fullmatch(
                r"ACK mask=(\d+) unit=(\d+) sample=([0-9a-f]+) status=([0-9a-f]+) misses=([0-9a-f]+)",
                line,
            )
            if not m:
                raise ValueError(line)
            mask, u = int(m[1]), int(m[2])
            if int(m[3], 16) != (TARGET + 15) & 0xFFFFFFFF:
                raise ValueError("wrong sample")
            reports[mask].append(
                Report(7, 1, u, TARGET + 15, int(m[4], 16), int(m[5], 16))
            )
    outcomes = {}
    for mask, acks in reports.items():
        if [r.unit for r in acks] != list(range(6)):
            raise ValueError("missing snapshot")
        for row in acks:
            if (
                row.status >> 24 != 1 + ((mask >> row.unit) & 1)
                or row.status & 31 != 3
                or row.misses
            ):
                raise ValueError(row)
        session, _ = release()
        try:
            session.finish(acks, now=TARGET + 15)
        except ValueError as err:
            if (
                mask == 63
                or session.state != "inhibit"
                or str(err) != "unverified scene activation"
            ):
                raise
        else:
            if mask != 63 or session.state != "settled" or session.generation != 2:
                raise ValueError("partial change marked complete")
        outcomes[mask] = session.state
    return {
        "scope": "Six system_mixer instances, local raw routing. Nominal 651 core cycles per tick. All release loss subsets after successful staging. No physical adapter, supervisor, interlock or timing proof.",
        "engine": (folder / "version").read_text().strip(),
        "cases": 64,
        "unit_frames": 8448,
        "post_fade_reports": 384,
        "terms": 86,
        "stage_writes_per_unit": 89,
        "apply_sample": TARGET,
        "last_blend_sample": TARGET + 15,
        "outputs_checked": ["Main L", "Main R"],
        "supervisor_states": outcomes,
        "sources": sources,
        "commands_sha256": sha(folder / "commands.hex"),
        "log_sha256": sha(folder / "run.log"),
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        (folder / "commands.hex").write_text(commands(), encoding="ascii", newline="\n")
    else:
        result = read(folder)
        Path(sys.argv[2]).write_text(
            json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
        )
        print(
            "PASS settled", list(result["supervisor_states"].values()).count("settled")
        )
