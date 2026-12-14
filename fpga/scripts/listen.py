# SPDX-License-Identifier: MIT
"""Prepare and independently check a short, original stereo routing demo."""

import argparse
import hashlib
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.fabric import checksum, compile_graph, pan

BUILD = ROOT / "build" / "listen"
RATE = 48000
PERIOD = 38400


def prepare():
    BUILD.mkdir(exist_ok=True, parents=True)
    # Original four-beat pattern. Each repeat has identical sources.
    beat = PERIOD // 4
    t = np.arange(beat) / RATE
    shape = (1 - np.exp(-600 * t)) * np.exp(-11 * t) * np.minimum(1, (0.2 - t) * 80)

    def note(hz, bright):
        phase = 2 * np.pi * hz * t
        return np.rint(
            6800 * shape * (np.sin(phase) + 0.18 * np.sin((3 if bright else 2) * phase))
        )

    bass = np.concatenate([note(hz, False) for hz in [146.83, 196, 220, 164.81]])
    bell = np.concatenate([note(hz, True) for hz in [587.33, 659.25, 783.99, 880]])
    stereo = np.tile(np.column_stack([bass, bell]), (4, 1)).astype(np.int32)
    np.savetxt(
        BUILD / "input.hex", (stereo << 12).view(np.uint32).flatten(), fmt="%08x"
    )
    center = pan(0)[0]
    scenes = [
        ([1, 0], [0, 1]),
        ([0, 1], [1, 0]),
        ([center, 0], [center, 0]),
        ([center, center], [center, center]),
    ]
    jobs = []
    for l, r in scenes:
        scene = compile_graph({"L": list(enumerate(l)), "R": list(enumerate(r))})
        jobs += scene.words + [checksum(scene.words)]
    np.savetxt(BUILD / "jobs.hex", np.asarray(jobs, dtype=np.uint32), fmt="%08x")


def load(path):
    return (
        np.fromiter((int(x, 16) for x in path.read_text().split()), dtype=np.uint32)
        .view(np.int32)
        .reshape(-1, 2)
    )


def verify(output):
    if "PASS listen stereo=153600 scenes=4" not in (BUILD / "run.log").read_text():
        raise ValueError("Missing HDL completion")
    actual = load(BUILD / "main.hex")
    inputs = load(BUILD / "input.hex").astype(np.int64)
    if actual.shape != (153600, 2):
        raise ValueError("Incomplete render")
    # Independent matrix reference, including ties-to-even bank blends.
    direct = np.array([[32768, 0], [0, 32768]])
    matrices = [
        direct,
        direct[::-1],
        np.array([[23170, 0], [23170, 0]]),
        np.full((2, 2), 23170),
    ]
    for i, matrix in enumerate(matrices):
        block = slice(i * PERIOD, (i + 1) * PERIOD)
        source = inputs[block]
        expected = np.rint((source @ matrix.T) / 32768)
        if i:
            previous = np.rint((source[:16] @ matrices[i - 1].T) / 32768)
            factor = np.arange(1, 17)[:, None] / 16
            expected[:16] = np.rint(previous * (1 - factor) + expected[:16] * factor)
        np.testing.assert_array_equal(actual[block], expected)
    pcm = np.rint(actual / 4096)
    if np.max(np.abs(pcm)) > 32767:
        raise ValueError("Demo clipping")
    output.parent.mkdir(exist_ok=True, parents=True)
    with wave.open(str(output), "wb") as wave_file:
        wave_file.setparams((2, 2, RATE, len(actual), "NONE", "uncompressed"))
        wave_file.writeframes(pcm.astype("<i2").tobytes())
    result = {
        "stereo_frames": len(actual),
        "rate": RATE,
        "scenes": 4,
        "exact_before_export": True,
        "hardware_recording": False,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--export", type=Path)
    args = cli.parse_args()
    if args.export:
        verify(args.export)
    else:
        prepare()
