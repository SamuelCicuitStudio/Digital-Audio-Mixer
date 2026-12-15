# SPDX-License-Identifier: MIT
"""Exercise strip prerequisites after real mixer bank switches."""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
import scene_session
from control import ROWS, compile_line
from fixed_point.fabric import checksum

MASKS = {0: 4095}


def routes(source):
    rows = {r: [] for r in ROWS}
    rows["Main L"] = [(source, 1)]
    return {0: rows}


def release(test, model=scene_session):
    controller = model.SceneSession(
        epoch=9,
        generation=1,
        settled_frame=0,
        active=routes(0),
        masks=MASKS,
        gateway=0,
        rate=192000,
        commit_lead=2,
    )
    writes, _ = controller.stage(
        routes(12 + test % 12 if test < 24 else 0), now=1, target=5
    )
    commits = controller.release(writes, now=2)
    return controller, writes[0].writes + commits[0].writes


def commands(model=scene_session):
    graphs, _ = compile_line(MASKS, 0, routes(0), rate=192000)
    words = graphs[0].words
    initial = (
        (2, 0),
        (3, 1),
        (0x900, 0),
        *((0x901, w) for w in words),
        (0x902, checksum(words)),
    )
    out = []
    for t in range(25):
        _, change = release(t, model)
        if len(initial) != 18 or len(change) != 18:
            raise ValueError("wrong write count")
        out.extend(f"{a:04x}{d:08x}\n" for a, d in initial + change)
    return "".join(out)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def baseline(folder):
    # A pinned reference copy, kept separate from the module used by the fixes.
    import importlib.util

    path = folder / "before.py"
    if sha(path) != "97c7403df6b7d2708e6db569fa8a56d9b4be6afac6f0b6e295c389550a3a3644":
        raise ValueError("expected the controller from 5fafad5")
    spec = importlib.util.spec_from_file_location("scene_before", path)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    return old


def confirm(model, test, status):
    s, _ = release(test, model)
    try:
        s.finish([model.Report(9, 1, 0, 20, status, 0)], now=20)
    except ValueError as err:
        if (str(err), s.state, s.generation) != (
            "unverified scene activation",
            "inhibit",
            1,
        ):
            raise
    else:
        if (s.state, s.generation) != ("settled", 2):
            raise ValueError("inconsistent generation")
    return s.state


def observations(log):
    if log.count("PASS scene_ready cases=25 checks=525\n") != 1 or "FAIL" in log:
        raise ValueError("incomplete run")
    rows = [x for x in log.splitlines() if x.startswith("READY ")]
    if len(rows) != 25:
        raise ValueError("snapshot count")
    for i, line in enumerate(rows):
        match = re.fullmatch(
            r"READY id=(\d+) frame=20 status=([0-9a-f]{8}) misses=00000000 left=([0-9a-f]{6}) partial=([0-9a-f]{8})",
            line,
        )
        if not match or int(match[1]) != i:
            raise ValueError("invalid snapshot")
        status, left, partial = (int(p, 16) for p in match.groups()[1:])
        missing = 12 <= i < 24
        loaded = (1 << (i % 12)) if i < 24 else 0
        if missing:
            loaded ^= 4095
        if (status, left, partial) != (
            0x02000003 | loaded << 12,
            0 if missing else 65536,
            16 if missing else 0,
        ):
            raise ValueError("unexpected audio or status")
        yield status, left, partial


def check(folder):
    old = baseline(folder)
    rtl = {
        p
        for p in Path("simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    }
    required = (
        rtl
        | {"audit/scene_ready." + ext for ext in ("v", "py", "sh")}
        | {
            "simulation/system.f",
            "build/vectors/system.cfg",
            "reference_models/control.py",
            "reference_models/scene_session.py",
            "reference_models/fixed_point/fabric.py",
            "tests/regression/test_scene_authority.py",
        }
    )
    source = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    if source.keys() != required or any(sha(Path(p)) != h for p, h in source.items()):
        raise ValueError("source mismatch")
    if sha(folder / "system.cfg") != source["build/vectors/system.cfg"]:
        raise ValueError("strip preset changed")
    if (folder / "commands.hex").read_text() != commands() or commands(
        old
    ) != commands():
        raise ValueError("unexpected command change")
    tests = []
    engine = {}
    for sim, label in (("iv", "Icarus"), ("vl", "Verilator")):
        version = (folder / (sim + ".version")).read_text().splitlines()[0]
        if label not in version:
            raise ValueError("wrong simulator")
        log = (folder / (sim + ".log")).read_text()
        parsed = list(observations(log))
        if tests and tests != parsed:
            raise ValueError("simulator disagreement")
        tests = parsed
        engine[sim] = version
    decisions = []
    for i, (status, left, partial) in enumerate(tests):
        before = confirm(old, i, status)
        after = confirm(scene_session, i, status)
        if before != "settled" or after != ("inhibit" if 12 <= i < 24 else "settled"):
            raise ValueError("unexpected scene decision")
        decisions.append(
            {
                "source": 12 + i % 12 if i < 24 else 0,
                "status": f"{status:08x}",
                "main_l": left,
                "partial": partial,
                "before": before,
                "after": after,
            }
        )
    rejected = []
    for token, mutant in (
        ("id=0 ", "id=1 "),
        ("02001003", "02000003"),
        ("misses=00000000", "misses=00000001"),
        ("left=010000", "left=000000"),
        ("partial=00000010", "partial=00000000"),
        ("PASS scene_ready", "stopped"),
    ):
        try:
            list(observations(log.replace(token, mutant, 1)))
        except ValueError:
            rejected.append(token)
        else:
            raise ValueError("undetected corruption")
    return {
        "scope": "One system_mixer, ideal 651-clock ticks, unity strip or missing upload. Synthetic report envelope. No host or hardware.",
        "engines": engine,
        "checks_per_engine": 525,
        "reports_per_engine": 25,
        "decisions": decisions,
        "rejected_log_mutations": rejected,
        "commands_sha256": sha(folder / "commands.hex"),
        "baseline_sha256": sha(folder / "before.py"),
        "sources": source,
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        (folder / "commands.hex").write_text(commands(), encoding="ascii", newline="\n")
    else:
        result = check(folder)
        Path(sys.argv[2]).write_text(
            json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
        )
        print(
            "PASS 25 paired snapshots, 12 missing uploads caught, six corrupted logs rejected"
        )
