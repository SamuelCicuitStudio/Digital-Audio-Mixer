# SPDX-License-Identifier: MIT
"""Compare external route admission with 42270d9 on every FLEX position."""

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
import control

OLD = "2da9a373b1e6e0095c8efc58725a4aa4fe3675205814d67ca9461642867816e4"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def baseline(path):
    if digest(path) != OLD:
        raise ValueError("need control.py from 42270d9 with LF line endings")
    spec = importlib.util.spec_from_file_location("before_B36", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def check(module):
    counts = Counter()
    mixes = hashlib.sha256()
    for pos in range(72):
        box, pin = divmod(pos, 12)
        pc = (box + 1) % 6
        mic = (pin + 1) % 12
        adc = 12 * box + mic
        masks = {box: 1 << mic, pc: 0}
        row = f"FLEX {pin + 1}"
        scene = {u: {r: [] for r in module.ROWS} for u in masks}
        before = {u: {r: [] for r in module.ROWS} for u in masks}
        before[box][row] = [(12 + mic, 0.5)]
        scene[box][row] = before[box][row] + [(36 + pos, 0.25)]
        cable = (f"out/{box}/{row}", f"adc/{adc}")
        host = (f"record/{pos}", f"net/{pos}")
        # One wire at a time. The host echo and the physical return each
        # close a different loop. A malformed declaration is never repaired.
        cases = [
            ("open", pos, None, None),
            ("host_loop", pos, host, "feedback"),
            ("socket_loop", pos, cable, "feedback"),
            ("numeric_alias", float(pos), host, "conflicting return"),
            (
                "capture_alias",
                pos,
                (f"record/0{pos}", host[1]),
                "invalid external endpoint",
            ),
            (
                "playback_alias",
                pos,
                (host[0], f"net/0{pos}"),
                "invalid external endpoint",
            ),
            (
                "output_alias",
                pos,
                (cable[0].lower(), cable[1]),
                "invalid external endpoint",
            ),
            (
                "input_alias",
                pos,
                (cable[0], f"adc/0{adc}"),
                "invalid external endpoint",
            ),
        ]
        if pos < 2:
            cases.append(("boolean_alias", bool(pos), host, "conflicting return"))
        for prior in (None, before):
            for label, slot, wire, error in cases:
                expected = error
                if module is not control and label.endswith("_alias"):
                    expected = None
                try:
                    graphs, warnings = module.compile_line(
                        masks,
                        pc,
                        scene,
                        returns=[slot],
                        extra=[] if wire is None else [module.Wire(*wire)],
                        previous=prior,
                    )
                except ValueError as exc:
                    if not expected or not str(exc).startswith(expected):
                        raise
                    counts[label + "_rejected"] += 1
                    continue
                if expected or warnings:
                    raise ValueError(
                        (pos, prior is not None, label, expected, warnings)
                    )
                counts[label + "_accepted"] += 1
                graph = graphs[box]
                if graph.rows[2 + pin] != ((12 + mic, 16384), (36 + pos, 8192)):
                    raise ValueError("AUX changed")
                if label == "open":
                    for word in graph.words:
                        mixes.update(word.to_bytes(4, "big"))
    return {"counts": dict(counts), "valid_aux_words_sha256": mixes.hexdigest()}


def main(old, output):
    previous, current = check(baseline(old)), check(control)
    if previous["valid_aux_words_sha256"] != current["valid_aux_words_sha256"]:
        raise ValueError("changed valid AUX writes")
    report = {
        "scope": "Offline scene compiler only. Two linked boxes, 72 positions, static and live fade. No physical cable discovery.",
        "baseline_control_sha256": OLD,
        "inputs_sha256": {
            p: digest(Path(p))
            for p in (
                "audit/route_endpoints.py",
                "reference_models/control.py",
                "reference_models/fixed_point/fabric.py",
            )
        },
        "before": previous,
        "after": current,
    }
    output.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print("PASS endpoint admission", current["counts"])


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
