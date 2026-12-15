# SPDX-License-Identifier: MIT
"""Compare the unfiltered, two-engine USB reconnect traces from U and V."""

import hashlib
import json
import sys
from pathlib import Path


def read(directory):
    report = json.loads((directory / "report.json").read_bytes())
    raw = (directory / "iv/wires.log").read_bytes()
    if raw != (directory / "vl/wires.log").read_bytes():
        raise ValueError("engine mismatch")
    if hashlib.sha256(raw).hexdigest() != report["trace_sha256"]:
        raise ValueError("trace digest mismatch")
    lines = raw.decode("ascii").splitlines()
    return report, [s.split() for s in lines]


def compare(old, new):
    before, a = read(old)
    after, b = read(new)
    sources = before["inputs_sha256"]
    changes = sorted(
        k for k, h in after["inputs_sha256"].items() if sources.get(k) != h
    )
    if changes != ["audit/usb_resume.py", "rtl/top/betty_system.v"] or (
        sources.keys() != after["inputs_sha256"].keys()
    ):
        raise ValueError("unexpected input difference")
    expected = [
        (rate, n, tick)
        for rate in (48000, 96000)
        for n in (6, 8)
        for tick in range(9, 68)
    ]
    changed_ticks = 0
    muted_samples = 0
    for key, left, right in zip(expected, a, b, strict=True):
        _rate, n, tick = key
        if len(left) != 12 or len(right) != 12 or tuple(map(int, left[:3])) != key:
            raise ValueError(("trace shape", key))
        if left[:10] != right[:10] or left[11] != right[11]:
            raise ValueError(("DAC or status drift", key))
        # Each interval begins one byte into slot 0 of its two TDM lanes.
        # Only capture frames R+2 and R+3 may change. Every changed sample
        # must have been present on U and all of its bytes must be zero on V.
        old_bytes = bytes.fromhex(left[10])
        wanted = bytearray(old_bytes)
        if len(wanted) != 64:
            raise ValueError(("recording length", key))
        for i in range(64):
            byte = (i % 32) + 1
            frame = tick + byte // 32
            if frame not in (22, 23, 40, 41, 58, 59):
                continue
            channel = (8 if i < 32 else 0) + (byte % 32) // 4
            if channel < n:
                if byte % 4 == 2:
                    if not any(old_bytes[i - 1 : i + 1]):
                        raise ValueError(("expected active stimulus", key, channel))
                    muted_samples += 1
                wanted[i] = 0
        if bytes.fromhex(right[10]) != wanted:
            raise ValueError(("recording outside suppression window", key))
        changed_ticks += old_bytes != wanted
    if (changed_ticks, muted_samples) != (36, 168):
        raise ValueError("missing startup change")
    return {
        "scope": "Two identical single-box USB stimuli. Both engines agree within each revision.",
        "before": before["trace_sha256"],
        "after": after["trace_sha256"],
        "changed_inputs": changes,
        "unchanged_dac_bits": len(a) * 512,
        "unchanged_status_intervals": len(a),
        "capture_intervals_changed": changed_ticks,
        "suppressed_frames_each_restart": [2, 3],
        "suppressed_channel_samples": muted_samples,
    }


if __name__ == "__main__":
    summary = compare(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS", summary)
