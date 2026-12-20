# SPDX-License-Identifier: MIT
"""A stage patch and a confirmed ring-out cut for the live RTL tests."""
import sys
from math import pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.live import bank, scene_words, show, suggest


def vectors():
    out = ROOT / "build/vectors"
    out.mkdir(parents=True, exist_ok=True)

    def write(name, values):
        (out / name).write_text("".join(f"{word:x}\n" for word in values), encoding="ascii")

    a, b = show(), show(bass=0.1875)
    c = show(bass=0.1875, house=0)
    commands = scene_words(a, 0, 1) + scene_words(b, 2, 2) + scene_words(c, 20, 3)
    assert len(commands) == 198
    write("show.cfg", ((addr << 32) | word for addr, word in commands))
    inputs = {12 + i: ((i + 1) * 65536) << 4 for i in range(8)}
    inputs.update({24: -65536 << 4, 25: -131072 << 4})
    expected = []
    for frame in range(38):
        if frame < 2:
            mix = a.mix(inputs)
        elif frame < 20:
            mix = b.transition(a, inputs, min(frame - 1, 16))
        else:
            mix = c.transition(b, inputs, min(frame - 19, 16))
        assert all(not (missing or clip) for _, missing, clip in mix)
        values = [x >> 4 for x, _, _ in mix[2:] + mix[:2]]
        expected.append(sum((v & 0xffffff) << (i * 24) for i, v in enumerate(values)))
    write("show.pcm", expected)
    coeffs = []
    for rate in (48000, 96000):
        cut = suggest(rate, (8 << 28) | (16 * rate // 1000), 8)
        coeffs.extend(word for _, word in bank(8, rate, cuts=[cut]))
    write("cut.cfg", coeffs)
    write("cut.pcm", (round(2000000 * sin(2*pi*i/96)) & 0xffffff for i in range(96)))
    print("PASS live vectors scenes=3 rates=2")


if __name__ == "__main__":
    vectors()
