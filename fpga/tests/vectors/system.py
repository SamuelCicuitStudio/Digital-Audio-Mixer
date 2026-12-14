# SPDX-License-Identifier: MIT
"""Worst-route integration fixture and independent per-frame PCM oracle."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from ethernet import ethernet, management
from fixed_point.fabric import checksum, compile_graph
from floating_point.strip import preset
from pc_peer import pattern


def scene(sign):
    # 14 buses. All terms execute. The 36 pairs cancel before rounding.
    main = [(12, sign)]
    for i in range(36):
        main.extend([(12 + i % 6, 0.125), (12 + i % 6, -0.125)])
    buses = {"L": main, "R": [(13, 1)]}
    for i in range(12):
        buses[i] = [(12 + i % 6, 1)]
    # The same connected PC offers both paths. Switch FLEX 7/8 between
    # local USB and NETWORK without double-routing either settled scene.
    for side in range(2):
        buses[6 + side] = [((24 if sign > 0 else 108) + side, 1)]
    graph = compile_graph(buses, budget=184)
    if graph.ticks != 184:
        raise ValueError("Stress fixture no longer fills the slot")
    return graph


def generate():
    first, second = scene(1), scene(-1)
    build = ROOT / "build"
    out = build / "vectors"
    out.mkdir(parents=True, exist_ok=True)

    def dump(name, values):
        (out / ("system." + name)).write_bytes(
            "".join(f"{i:x}\n" for i in values).encode("ascii")
        )

    dump(
        "cfg",
        preset(count=12)
        + first.words
        + [checksum(first.words)]
        + second.words
        + [checksum(second.words)],
    )
    words = {12 + i: (i + 1) * 65536 * 16 for i in range(6)}
    expected = []
    for n in range(20):
        for side in range(2):
            words[24 + side] = (~((side + 1) * 65536)) * 16
            if n:
                words[108 + side] = pattern(2, n, 96000, 72).pcm[side] * 16
        step = min(16, max(0, n - 1))
        row = first.mix(words) if not step else second.transition(first, words, step)
        frame = (
            [0] * 6
            + [round(x / 16) for x, _, _ in row[8:]]
            + [x // 16 for x, _, _ in row[:2]]
        )
        expected.append(sum((x & 0xFFFFFF) << (i * 24) for i, x in enumerate(frame)))
    dump("dac", expected)
    dump("arp", management())
    dump(
        "net",
        b"".join(
            ethernet(pattern(2, n + 1, r, 72))
            for r in (48000, 96000, 192000)
            for n in range(20)
        ),
    )
    for extension in ("cfg", "net"):
        (out / ("linked." + extension)).write_bytes(
            (out / ("system." + extension)).read_bytes()
        )
    report = {
        "terms": len(first.words),
        "pass": first.ticks,
        "short": [125000000 // fs for fs in (48000, 96000, 192000)],
        "change_at": 2,
        "flex_7_8": "USB 1/2 to NETWORK 1/2, 16 samples",
    }
    (build / "system_study.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii"
    )
    print(report)


if __name__ == "__main__":
    generate()
