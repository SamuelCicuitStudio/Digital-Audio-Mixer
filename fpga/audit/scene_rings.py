# SPDX-License-Identifier: MIT
"""Exhaust all old/new binary route pairs on a ring of two to six mixers."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from control import ROWS, Wire, compile_line
from scene_session import SceneSession


def sweep(size):
    full = (1 << size) - 1
    units = range(size)
    masks = dict.fromkeys(units, 1)
    # Each box can send ADC 0 to its Main L or silence that send.
    # Each Main L feeds ADC 0 at the next box. One break opens the ring.
    wires = [Wire(f"out/{u}/Main L", f"adc/{12 * ((u + 1) % size)}") for u in units]
    scenes = []
    for mask in range(full + 1):
        rows = {u: {k: [] for k in ROWS} for u in units}
        for u in units:
            if mask >> u & 1:
                rows[u]["Main L"] = [(0, 0.5)]
        try:
            compile_line(masks, 0, rows, extra=wires, rate=192000)
        except ValueError as exc:
            if mask != full or str(exc) != "feedback":
                raise
        else:
            if mask == full:
                raise ValueError("admitted closed static ring")
            scenes.append(rows)

    accepted = rejected = 0
    unsafe = 0
    for old, active in enumerate(scenes):
        controller = SceneSession(
            epoch=1,
            generation=20,
            settled_frame=1,
            active=active,
            masks=masks,
            gateway=0,
            rate=192000,
            commit_lead=2,
            extra=wires,
        )
        for new, candidate in enumerate(scenes):
            # Independent oracle. A lost commit leaves the old switch at that
            # member. For any partial delivery the ring is closed iff all its
            # resulting switch bits are one. All-or-nothing delivery is safe
            # here after the fade because both static presets have a break.
            hazards = sum(
                1
                for delivered in range(full + 1)
                if (old & ~delivered | new & delivered) == full
            )
            unsafe += hazards
            if bool(hazards) != (old | new == full):
                raise ValueError("oracle mismatch")
            try:
                writes, _ = controller.stage(candidate, now=2, target=6)
            except ValueError as exc:
                if not hazards or str(exc) != "feedback":
                    raise
                rejected += 1
            else:
                if hazards or [r.unit for r in writes] != list(units):
                    raise ValueError((size, old, new, "missing rejection or writes"))
                controller.discard()
                accepted += 1
            if controller.state != "settled" or controller.generation != 20:
                raise ValueError("unexpected state")
    if rejected != 3**size - 2 * (2**size) + 1 or accepted + rejected != full**2:
        raise ValueError("pair count")
    return {
        "units": size,
        "static_scenes": len(scenes),
        "static_rejected": 1,
        "pairs": full**2,
        "admitted": accepted,
        "blocked": rejected,
        "delivery_patterns": full**2 * (full + 1),
        "closed_after_partial_delivery": unsafe,
    }


def run():
    rows = [sweep(n) for n in range(2, 7)]
    source = {
        p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
        for p in (
            "audit/scene_rings.py",
            "reference_models/control.py",
            "reference_models/scene_session.py",
            "reference_models/fixed_point/fabric.py",
        )
    }
    return {
        "scope": "Controller model only. One on/off send per unit into a declared ring, no HDL, simulated audio or external mute. Delivery counts are oracle enumerations.",
        "sizes": rows,
        "sources": source,
        "totals": {k: sum(row[k] for row in rows) for k in rows[0] if k != "units"},
    }


if __name__ == "__main__":
    result = run()
    Path(sys.argv[1]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS ring admission", result["totals"])
