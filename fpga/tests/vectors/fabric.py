# SPDX-License-Identifier: MIT
"""Independent arithmetic, scheduling and validity oracle for tb_fabric."""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.fabric import checksum, compile_graph, console, local


def generate():
    build = ROOT / "build"
    (build / "vectors").mkdir(parents=True, exist_ok=True)
    rng = random.Random(0xB37A)
    count = outputs = longest = 0
    file = (build / "vectors" / "fabric.hex").open("w", encoding="ascii", newline="\n")

    def line(*args):
        file.write(" ".join(f"{int(i) & 0xFFFFFFFF:x}" for i in args) + "\n")

    def setup(graph, at=0, gen=1, reset=True):
        if reset:
            line(0, 0, 0)
        line(1, 0, 0)
        for word in graph.words:
            line(2, word, 0)
        line(3, checksum(graph.words), 0, gen, at)

    def play(graph, samples, tick=0, gen=1, old=None, step=16, fail=0):
        nonlocal count, outputs, longest
        for src, value in samples.items():
            line(4, src, value)
        result = (
            graph.mix(samples) if old is None else graph.transition(old, samples, step)
        )
        clocks = graph.ticks + 2 + (old.ticks if step < 16 else 0)
        line(5, tick, fail, gen, len(result), clocks)
        for x, p, c in result:
            line(x, p, c)
        count += 1
        outputs += len(result)
        longest = max(longest, clocks)

    def noise():
        return rng.randrange(-(2**31), 2**31)

    maximum = 0
    for mask in range(4096):
        g = local(mask)
        maximum = max(maximum, g.ticks)
        samples = {i: noise() for i in [*range(12), 72, 73]}
        setup(g)
        play(g, samples)
    for graph in (
        console(),
        console(insert=False, mute=(0, 1), listen="AFL"),
        console(solo=(2,), destructive=True),
    ):
        setup(graph)
        play(graph, {i: noise() for i in range(96)})
        play(graph, {2: noise(), 12: noise()}, 1)
        play(graph, {}, 2)
    # Two dense 192-way mixes, two cascaded buses, exact overload and cancellation.
    dense = compile_graph(
        {
            "all": [(i, 1) for i in range(192)],
            "alternate": [(i, (-1) ** i) for i in range(192)],
            "pair": [("all", 0.5), ("alternate", 0.5)],
            "copy": [("pair", -1)],
        }
    )
    setup(dense)
    for tick, fn in enumerate(
        [
            lambda i: -(2**31),
            lambda i: 2**31 - 1,
            lambda i: (-1) ** i * 2**30,
            lambda i: noise(),
        ]
    ):
        play(dense, {i: fn(i) for i in range(192)}, tick)
    play(dense, {0: -1, 191: 1}, 4)
    # Change all coefficients with the same physical bus order and full input bank.
    other = compile_graph(
        {
            name: [(i, -0.125) for i in range(192)] if j < 2 else [(j, 1)]
            for j, name in enumerate(dense.names)
        }
    )
    setup(other, 6, 2, False)
    play(dense, {191: 123}, 5)
    for step in range(1, 17):
        play(other, {i: noise() for i in range(192)}, 5 + step, 2, dense, step)
    fan = compile_graph({str(i): [(191, 1)] for i in range(60)})
    setup(fan)
    play(fan, {191: 2**31 - 1})
    play(fan, {})
    # A 481-tick table is rejected even though the RAM can hold it.
    line(1, 0, 0)
    words = [1] * 473 + [(1 << 26) | 1]
    for w in words:
        line(2, w, 0)
    line(3, checksum(words), 1, 2, 2)
    # Self-reference, unfinished, bad checksum, generation mismatch, late commit.
    line(1, 0, 0)
    line(2, (192 << 18) | (1 << 26) | 32768, 1)
    line(1, 0, 0)
    line(2, 32768, 0)
    line(3, checksum([32768]), 1, 2, 2)
    for digest, gen in ((0, 2), (checksum(fan.words), 1)):
        line(1, 0, 0)
        for w in fan.words:
            line(2, w, 0)
        line(3, digest, 1, gen, 2)
    setup(fan, 2, 2, False)
    play(fan, {191: 530}, 3, fail=1)
    line(6, 0, 0)
    file.close()
    study = {
        "seed": 0xB37A,
        "masks": 4096,
        "outputs": outputs,
        "frames": count,
        "max_local_pass": maximum,
        "dense_pass": dense.ticks,
        "fanout_pass": fan.ticks,
        "longest": longest,
    }
    (build / "fabric_study.json").write_text(
        json.dumps(study, indent=2) + "\n", encoding="ascii"
    )
    print(study)


if __name__ == "__main__":
    generate()
