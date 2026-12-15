# SPDX-License-Identifier: MIT
"""Validate the recording and playback observations during ownership changes."""

import hashlib
import json
import sys
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected():
    # Six boxes, leader at position 2. On a direct handoff the old
    # request clears one hop per tick. Seven quiet ticks precede selection.
    leader = 2
    for rate in (48000, 96000):
        previous = None
        for i, pc in enumerate([0, 5, 2, 0, 2, 5, 0]):
            start = i * 36
            if previous is None:
                decision = 6 + 3
            else:
                decision = start + abs(leader - previous) + 8
            grant = decision + abs(pc - leader)
            fresh = grant + 4
            # The last eight bits of each observation interval open the
            # next serial frame, so count starts through start+36.
            yield {
                "rate": rate,
                "start": start,
                "pc": pc,
                "grant": grant,
                "fresh": fresh,
                "starts": start + 37 - fresh,
            }
            previous = pc


def check(log):
    rows = list(expected())
    records = ["MOVE " + " ".join(f"{k}={v}" for k, v in r.items()) for r in rows]
    summary = "PASS handoff moves=12 sessions=14 frames=504 return_checks=2520"
    if any("FAIL" in s or "%Error" in s for s in log):
        raise ValueError("simulation failure")
    actual = [s for s in log if s.startswith(("MOVE ", "PASS "))]
    if records + [summary] != actual:
        for a, b in zip(records + [summary], actual, strict=True):
            if a != b:
                raise ValueError(("handoff", a, b))
        raise ValueError("incomplete")
    return rows


def serial_words(row, frame, lane):
    # PCM in a 32-bit container, MSB first. Box 5 has twelve inputs.
    pc = row["pc"]
    if frame < row["fresh"]:
        return bytes(32)
    tag = frame - 3
    if tag <= row["grant"]:
        raise ValueError("source predates authorization")
    words = []
    for ch in range(lane * 8, lane * 8 + 8):
        if ch >= (12 if pc == 5 else 6):
            words.append(bytes(4))
        else:
            words.append(bytes((224 + pc, tag >> 4, (tag & 15) * 16 + ch, 0)))
    return b"".join(words)


def serial_intervals():
    for row in expected():
        for tick in range(row["start"], row["start"] + 36):
            pair = []
            for lane in (0, 1):
                current = serial_words(row, tick, lane)
                following = serial_words(row, tick + 1, lane)
                # Each interval starts one byte into the serial frame.
                pair.append(int.from_bytes(current[1:] + following[:1], "big"))
            yield row["rate"] // 48000 - 1, tick, row["pc"], pair


def check_pins(lines):
    if len(lines) != 504 * 256:
        raise ValueError("serial duration")
    count = 0
    ones = [0] * 12
    for rate, tick, pc, pair in serial_intervals():
        for edge in range(256):
            fields = lines[count].split()
            if len(fields) != 4 or tuple(map(int, fields[:3])) != (rate, tick, edge):
                raise ValueError(("serial order", count))
            actual = int(fields[3], 16)
            wanted = sum(
                ((v >> (255 - edge)) & 1) << (2 * pc + i) for i, v in enumerate(pair)
            )
            if len(fields[3]) != 3 or actual != wanted:
                raise ValueError(("pins", rate, tick, edge, wanted, actual))
            for i in (pc * 2, pc * 2 + 1):
                ones[i] += (actual >> i) & 1
            count += 1
    if [i for i, n in enumerate(ones) if n] != [0, 4, 10, 11]:
        raise ValueError("insufficient lane coverage")
    return count * 12, ones


def negative_pins(lines):
    # The decoded host is on position 5 at 48 kHz in the second segment.
    failures = []
    for tick, edge, mask, name in (
        (36, 0, 1, "old box after loss"),
        (49, 0, 1 << 10, "early transfer"),
        (53, 12, 3 << 10, "mixed lanes"),
        (54, 19, 1 << 11, "nonzero padding"),
        (61, 140, 1 << 11, "inactive FLEX"),
        (63, 8, 1 << 4, "unauthorized peer"),
    ):
        index = tick * 256 + edge
        altered = lines.copy()
        altered[index] = (
            f"0 {tick} {edge} {int(lines[index].split()[-1], 16) ^ mask:03x}"
        )
        try:
            check_pins(altered)
        except ValueError as exc:
            if not isinstance(exc.args[0], tuple) or exc.args[0][:4] != (
                "pins",
                0,
                tick,
                edge,
            ):
                raise
            failures.append(name)
        else:
            raise ValueError("accepted " + name)
    return failures


def report(folder):
    hashes = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    sources = {
        "audit/usb_handoff.v",
        "audit/usb_handoff.sh",
        "simulation/system.f",
        "build/vectors/system.cfg",
        *(
            s
            for s in Path("simulation/system.f").read_text().splitlines()
            if s.startswith("rtl/")
        ),
    }
    if hashes.keys() != sources or any(sha(Path(p)) != h for p, h in hashes.items()):
        raise ValueError("sources changed")
    if sha(folder / "system.cfg") != hashes["build/vectors/system.cfg"]:
        raise ValueError("configuration changed")
    log = (folder / "run.log").read_text().splitlines()
    rows = check(log)
    path = folder / "recording.log"
    lines = path.read_text().splitlines()
    bits, ones = check_pins(lines)
    version = (folder / "version").read_text().strip()
    if "Verilator" not in version:
        raise ValueError("engine")
    return {
        "scope": "Six complete mixers with synchronized ticks. Timing leader at position 2. "
        "Change the decoded Ethernet host session with all USB attachments high. "
        "No simultaneous requests, physical unplug, missing cables, host packets or USB endpoint queues.",
        "engine": version,
        "sessions": rows,
        "positions": "Zero based. Grant and first fresh recording frame are absolute within each sample rate.",
        "frames": 504,
        "handoffs": 12,
        "serial_recording_bits": bits,
        "one_bits_per_lane": ones,
        "pin_trace_sha256": sha(path),
        "rejected_trace_mutations": negative_pins(lines),
        "usb_return_row_checks": 504 * 5,
        "inputs_sha256": {
            **hashes,
            "audit/usb_handoff.py": sha(Path("audit/usb_handoff.py")),
        },
    }


if __name__ == "__main__":
    result = report(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS handoff", result["serial_recording_bits"])
