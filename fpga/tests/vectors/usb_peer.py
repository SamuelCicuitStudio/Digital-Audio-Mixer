# SPDX-License-Identifier: MIT
"""Behavioral controller queues. Simulate host intervals with integer phase."""

import json
from pathlib import Path


def service(rate, ppm, fault=False):
    nominal = rate // 8000
    target = 4 * nominal
    capacity = 2 * target
    play = target
    capture = target
    low = high = target
    silent = dropped = 0
    step = nominal * (1000000 + ppm)
    phase = 0
    max_recovery = None
    feedback = None
    for n in range(16000):
        frames, phase = divmod(phase + step, 1000000)
        # Device consumes playback, writes capture, then receives host service.
        silent += max(0, frames - play)
        dropped += max(0, capture + frames - capacity)
        play = max(0, play - frames)
        capture = min(capacity, capture + frames)
        if not fault or not 100 <= n < 112:
            if not fault or not 2048 <= n < 4096:
                feedback = frames
            else:
                feedback = nominal
            play += min(
                capacity - play, feedback + max(-1, min(1, target - play - feedback))
            )
            capture -= min(
                capture, feedback + max(-1, min(1, capture - feedback - target))
            )
        low = min(low, play, capture)
        high = max(high, play, capture)
        if n >= 112 and max_recovery is None and play == capture == target:
            max_recovery = n - 111
        if not 0 <= low <= high <= capacity:
            raise AssertionError("Unbounded queue")
    if (
        fault != (silent > 0 and dropped > 0)
        or not max_recovery
        or max_recovery > target + 2
    ):
        raise AssertionError("Service recovery")
    if not fault and (silent or dropped):
        raise AssertionError("Unexpected loss")
    return {
        "rate": rate,
        "ppm": ppm,
        "interrupted": fault,
        "low": low,
        "high": high,
        "silent": silent,
        "dropped": dropped,
        "refill_intervals": max_recovery,
    }


if __name__ == "__main__":
    results = [
        service(rate, ppm, loss)
        for rate in (48000, 96000, 192000)
        for ppm in (-100, 100)
        for loss in (False, True)
    ]
    path = Path(__file__).resolve().parents[2] / "build" / "usb_study.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(results, indent=2) + "\n", encoding="ascii")
    for result in results:
        print(result)
