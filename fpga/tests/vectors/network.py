# SPDX-License-Identifier: MIT
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from ethernet import ethernet, management, wire
from pc_peer import RATES, Playout, loopback, pattern


def drift(rate, ppm):
    phase = 0
    host = 0
    queue = Playout(rate, 72, 0)
    for _ in range(2):
        queue.insert(pattern(2, host, rate, 72))
        host += 1
    for cursor in range(rate // 2):
        if queue.play() != pattern(2, cursor, rate, 72).pcm:
            raise ValueError("Drift mismatch")
        count, phase = divmod(phase + 1000000 + ppm, 1000000)
        if len(queue.queue) + count < 1:
            count += 1
        elif len(queue.queue) + count > 3:
            count -= 1
        for _ in range(count):
            if not queue.insert(pattern(2, host, rate, 72)):
                raise ValueError("Queue overrun")
            host += 1
    return {"ppm": ppm, "rate": rate, "high": queue.high, "missing": queue.lost}


def generate():
    build = ROOT / "build"
    out = build / "vectors"
    out.mkdir(parents=True, exist_ok=True)

    # A contiguous stream of golden packets, observed on the byte interface.
    def write(name, packets):
        (out / ("network." + name)).write_bytes(
            "".join(f"{b:02x}\n" for packet in packets for b in packet).encode("ascii")
        )

    def ingress(n):
        return ethernet(pattern(2, n, 96000, 12))

    def faulty(position, fix_crc):
        frame = bytearray(ingress(4))
        frame[position] ^= 1
        return wire(bytes(frame[8:-4])) if fix_crc else bytes(frame)

    # Reorder, duplicate, verified first four ticks, errors, out of window.
    incoming = [ingress(i) for i in (0, 2, 1, 2, 3)]
    incoming += [
        faulty(85, False),
        faulty(85, True),
        faulty(32, True),
        ethernet(pattern(2, 4, 96000, 12), 0x2000),
        ingress(9),
        ingress(0),
    ]
    incoming += [ingress(5), ingress(6), ingress(7)]
    write("rx", incoming)
    write("tx", [ethernet(pattern(1, i, 96000, 12)) for i in range(8)])
    write("arp", [management()])
    study = {
        "datagrams": [loopback(rate) for rate in RATES],
        "servo": [drift(r, p) for r in RATES for p in (-100, 100)],
        "length": len(ingress(0)),
        "inputs": len(incoming),
    }
    (build / "network_study.json").write_text(
        json.dumps(study, indent=2) + "\n", encoding="ascii"
    )
    print(study)


if __name__ == "__main__":
    generate()
