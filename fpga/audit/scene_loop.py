# SPDX-License-Identifier: MIT
"""Check a partial scene change against two mixers and an independent recurrence."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from control import ROWS, Wire, compile_line
from fixed_point.fabric import checksum
from scene_session import SceneSession

UNITS = (0, 5)
MASKS = {u: 7 for u in UNITS}
WIRES = (Wire("out/5/Main L", "adc/0"), Wire("out/0/Main L", "adc/60"))


def scene(live):
    result = {u: {name: [] for name in ROWS} for u in UNITS}
    for u in UNITS:
        result[u]["Main L"] = [(1, 1), (0 if u == live else 2, 3)]
    return result


def load(graph, target, generation):
    return [
        (2, target),
        (3, generation),
        (0x900, 0),
        *((0x901, w) for w in graph.words),
        (0x902, checksum(graph.words)),
    ]


def prepare():
    stream = []
    decisions = []
    for cables in range(4):
        wires = tuple(w for i, w in enumerate(WIRES) if cables >> i & 1)
        old, new = scene(0), scene(5)
        a, _ = compile_line(MASKS, 0, old, extra=wires, rate=192000)
        b, _ = compile_line(MASKS, 0, new, extra=wires, rate=192000)
        prior = {u: load(a[u], 0, 1) for u in UNITS}
        later = {u: load(b[u], 5, 2) for u in UNITS}
        commands = [word for u in UNITS for word in prior[u] + later[u]]
        if len(commands) != 76 or (stream and commands != stream):
            raise ValueError("stimulus changes with return wiring")
        stream = commands
        controller = SceneSession(
            epoch=1,
            generation=1,
            settled_frame=0,
            active=old,
            masks=MASKS,
            gateway=0,
            rate=192000,
            commit_lead=2,
            extra=wires,
        )
        try:
            staged, _ = controller.stage(new, now=1, target=5)
        except ValueError as err:
            if cables != 3 or str(err) != "feedback" or controller.state != "settled":
                raise
            decisions.append("reject before staging")
        else:
            committed = controller.release(staged, now=2)
            if cables == 3 or len(staged) != 2:
                raise ValueError("admission mismatch")
            for s, c in zip(staged, committed, strict=True):
                if list(s.writes + c.writes) != later[s.unit]:
                    raise ValueError("different writes from admitted scene")
            decisions.append("admit")
    return "".join(f"{a:04x}{d:08x}\n" for a, d in stream), decisions


def reference(cables, delivery):
    """Compute directly from the preceding PCM outputs. No fabric model."""
    previous = [0, 0]
    counts = [0, 0]
    for n in range(36):
        steps = [min(16, max(0, n - 4)) if delivery >> i & 1 else 0 for i in range(2)]
        weights = (16 - steps[0], steps[1])
        now = []
        for i in range(2):
            feed = previous[1 - i] if cables >> i & 1 else 0
            # Products and weighted sums are exact binary fractions here.
            value = 65536 + round(3 * weights[i] * feed / 16)
            limit = (1 << 23) - 1
            counts[i] += int(value > limit)
            now.append(min(value, limit))
        previous = now
        yield (*now, *counts)


def verify(log):
    if log.count("PASS loop cases=16 pairs=576 checks=1152\n") != 1 or "FAIL" in log:
        raise ValueError("incomplete run")
    rows = [s for s in log.splitlines() if s.startswith("PAIR ")]
    if len(rows) != 576:
        raise ValueError("pair count")
    results = []
    for cables in range(4):
        for delivery in range(4):
            first = None
            peak = 0
            for n, truth in enumerate(reference(cables, delivery)):
                index = 36 * (cables * 4 + delivery) + n
                line = f"PAIR {cables} {delivery} {n} {truth[0]:06x} {truth[1]:06x} {truth[2]:08x} {truth[3]:08x}"
                if rows[index] != line:
                    raise ValueError((index, rows[index], line))
                peak = max(peak, *truth[:2])
                if first is None and any(truth[2:]):
                    first = n
            if (first is not None) != (cables == 3 and delivery >= 2):
                raise ValueError("unexpected clipping case")
            results.append(
                {
                    "return_mask": cables,
                    "commit_mask": delivery,
                    "first_clip": first,
                    "peak": peak,
                    "last_pair": truth[:2],
                    "clip_counts": truth[2:],
                }
            )
    return results


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review(folder):
    commands, decisions = prepare()
    if (folder / "words.hex").read_text() != commands:
        raise ValueError("different commands")
    expect = {
        p
        for p in Path("simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    }
    expect.update(
        [
            "simulation/system.f",
            "audit/scene_loop.sh",
            "audit/scene_loop.py",
            "audit/scene_loop.v",
            "reference_models/control.py",
            "reference_models/scene_session.py",
            "reference_models/fixed_point/fabric.py",
        ]
    )
    source = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    if source.keys() != expect or any(sha(Path(p)) != h for p, h in source.items()):
        raise ValueError("source mismatch")
    engines = {}
    traces = {}
    for engine, tool in (("iv", "Icarus"), ("vl", "Verilator")):
        version = (folder / (engine + ".version")).read_text().splitlines()[0]
        if tool not in version:
            raise ValueError("wrong tool")
        logs = (folder / (engine + ".log")).read_text()
        cases = verify(logs)
        engines[engine] = version
        trace = "\n".join(s for s in logs.splitlines() if s.startswith("PAIR "))
        traces[engine] = hashlib.sha256(trace.encode()).hexdigest()
    if len(set(traces.values())) != 1:
        raise ValueError("trace disagreement")
    edits = {
        "state order": trace.replace("PAIR 0 0 0 ", "PAIR 0 1 0 ", 1),
        "sample": trace.replace("010000 ", "010001 ", 1),
        "clip count": trace.replace("00000000 ", "00000001 ", 1),
        "missing": trace.split("\n", 1)[1],
    }
    for tag, data in edits.items():
        try:
            verify(data + "\nPASS loop cases=16 pairs=576 checks=1152\n")
        except ValueError:
            continue
        raise ValueError(tag)
    return {
        "scope": "Two system_mixer instances, one digital sample of delay in each return. Forced transition only in this bench. No analog path, clock drift, link or external interlock.",
        "engines": engines,
        "sources": source,
        "pair_trace_sha256": traces,
        "commands_sha256": sha(folder / "words.hex"),
        "admission_by_return_mask": decisions,
        "cases": cases,
        "rejected_mutations": list(edits),
        "target": 5,
        "end_of_fade": 20,
        "cycles_per_tick": 651,
        "pairs_per_engine": 576,
    }


if __name__ == "__main__":
    out = Path(sys.argv[1])
    if len(sys.argv) == 2:
        words, admission = prepare()
        (out / "words.hex").write_text(words, encoding="ascii", newline="\n")
        print(admission)
    else:
        data = review(out)
        Path(sys.argv[2]).write_text(
            json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
        )
        print("PASS loop", [c for c in data["cases"] if c["first_clip"] is not None])
