# SPDX-License-Identifier: MIT
"""Validate every fresh recording trial and a common two-engine subset."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cases(full):
    for depth in range(9):
        if full or depth in (0, 4, 8):
            for offset in range(256) if full else (0, 8, 254, 255):
                yield depth, offset, 0, 0
        if full or depth in (0, 8):
            for shift in range(5):
                for pause in range(5):
                    yield depth, 128, shift, pause


def check(lines, full):
    data = iter(lines)
    slots = 0
    observations = []
    per_depth = Counter()
    starts = Counter()
    for index, case in enumerate(cases(full), start=1):
        row = next(data, "").split()
        if len(row) != 8 or row[0] != "TRIAL" or tuple(map(int, row[1:5])) != case:
            raise ValueError(("order", index, row, case))
        depth, offset, _shift, pause = case
        live, last, total = map(int, row[5:])
        # Eight initial synchronization bits are not part of a frame.
        # Slot counts include detached silence and any final partial frame.
        slots += 2 * (8 * (2 * depth + pause + 10) + offset // 32)
        if total != slots:
            raise ValueError(("slots", index, total, slots))
        # The bench checks each channel, padding and consecutive ADC tags.
        # It records the last *complete* frame, excluding any trailing slots.
        first = last - live + 1
        if live < 4 or first <= depth or last >= 2 * depth + 9:
            raise ValueError(("frame origin", index, first, last, live))
        per_depth[str(depth)] += 1
        starts[str(first - depth)] += 1
        observations.append((*case, live, last))
    minimum = min(r[4] for r in observations)
    summary = (
        f"PASS fresh trials={len(observations)} slots={slots} minimum_run={minimum}"
    )
    if list(data) != [summary]:
        raise ValueError(("summary", summary))
    return {
        "trials": len(observations),
        "distinct_settings": len({r[:4] for r in observations}),
        "per_depth": dict(per_depth),
        "complete_slots_checked": slots,
        "complete_fresh_frames": sum(r[4] for r in observations),
        "minimum_consecutive_fresh_frames": minimum,
        "first_fresh_adc_id_minus_partial_id": dict(sorted(starts.items())),
        "normalized_trace_sha256": hashlib.sha256(
            ("\n".join(lines) + "\n").encode("ascii")
        ).hexdigest(),
    }, observations


def records(path):
    log = path.read_text().splitlines()
    if any("FAIL" in line or "ERROR" in line or "%Error" in line for line in log):
        raise ValueError(path)
    return [line for line in log if line.startswith(("TRIAL ", "PASS fresh "))]


def challenge(lines):
    rejected = []
    fields = lines[0].split()
    for label, column, value in (
        ("old ADC tag", 6, int(fields[5]) - 1),
        ("short live run", 5, 3),
        ("wrong slot count", 7, int(fields[7]) - 2),
        ("wrong depth", 1, 1),
    ):
        changed = fields.copy()
        changed[column] = str(value)
        try:
            check([" ".join(changed), *lines[1:]], False)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("accepted " + label)
    return rejected


def report(folder):
    files = {
        p: h
        for h, p in (
            line.split() for line in (folder / "sources").read_text().splitlines()
        )
    }
    expected = {
        "audit/usb_fresh.v",
        "audit/usb_fresh.sh",
        "simulation/system.f",
        *(
            p
            for p in Path("simulation/system.f").read_text().splitlines()
            if p.startswith("rtl/")
        ),
    }
    if files.keys() != expected or any(sha(Path(p)) != h for p, h in files.items()):
        raise ValueError("source mismatch")
    smoke = records(folder / "smoke.log")
    if records(folder / "iv.log") != smoke:
        raise ValueError("different Icarus and Verilator observations")
    subset, common = check(smoke, False)
    sweep, all_rows = check(records(folder / "sweep.log"), True)
    by_key = {}
    for row in all_rows + common:
        if by_key.setdefault(row[:4], row[4:]) != row[4:]:
            raise ValueError(("inconsistent rerun", row))
    versions = [
        (folder / p).read_text().splitlines()[0] for p in ("version", "iv-version")
    ]
    if "Verilator" not in versions[0] or "Icarus" not in versions[1]:
        raise ValueError("tool version missing")
    return {
        "scope": "Single betty_system. Both serial recording outputs, 12 inputs. "
        "One tick per 256 serial cycles after attachment. Synthetic bit clock "
        "at core/5. No PC packets, analog path, asynchronous phase drift or physical timing.",
        "coverage": "For each initial ADC occupancy from 0 to 8, attach at every bit "
        "offset with no pause. Then attach at bit 128 with 0 to 4 frames of ADC "
        "pause and 0 to 4 serial cycles to first tick. This repeats one setting per depth.",
        "engines": versions,
        "two_engine_subset": subset,
        "verilator_sweep": sweep,
        "checker_challenges": challenge(smoke),
        "inputs_sha256": {
            **files,
            "audit/usb_fresh.py": sha(Path("audit/usb_fresh.py")),
        },
    }


if __name__ == "__main__":
    result = report(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS fresh", result["verilator_sweep"])
