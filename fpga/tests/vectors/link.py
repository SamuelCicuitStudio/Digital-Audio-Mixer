# SPDX-License-Identifier: MIT
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from link import crc_append, parse, record, servo


def generate():
    build = ROOT / "build"
    (build / "vectors").mkdir(exist_ok=True, parents=True)
    epoch = 0xDEADBEEF
    time = 0x0123456789ABCDEF
    gen = 0x5A23
    values = [(-1) ** i * (i * 531 + 1) if i % 5 else None for i in range(72)]
    values[1] = -(2**23)
    values[2] = 2**23 - 1
    data = record(epoch, time, gen, values)
    assert parse(data, epoch, time, gen, 72) == values

    def flip(i):
        return data[:i] + bytes([data[i] ^ 1]) + data[i + 1 :]

    trials = [
        data,
        flip(16),
        flip(60),
        flip(324),
        record(epoch + 1, time, gen, values),
        record(epoch, time - 1, gen, values),
        record(epoch, time, gen + 1, values),
        crc_append(flip(11)[:-4]),
        crc_append(flip(36)[:-4]),
        crc_append(flip(33)[:-4]),
        data,
    ]
    path = build / "vectors" / "link.hex"
    path.write_bytes("".join(f"{b:02x}\n" for t in trials for b in t).encode("ascii"))
    levels = {}
    for count in (12, 60, 72, 192):
        size = len(record(1, 1, 1, [None] * count))
        levels[count] = [
            {
                "rate": r,
                "bytes": size,
                "ethernet_mbps": (size + 38) * 8 * r / 1e6,
                "raw_mbps": size * 8 * r / 1e6,
                "raw_occupancy": [
                    round(size * 8 * r / 1e6 / b, 6) for b in (491.52, 614.4, 768)
                ],
            }
            for r in (48000, 96000, 192000)
        ]
    study = {
        "records": len(trials),
        "check": data[-4:].hex(),
        "loads": levels,
        "time_error_ticks": [servo(ppm, 83) for ppm in (-100, -50, 50, 100)],
    }
    (build / "link_study.json").write_text(
        json.dumps(study, indent=2) + "\n", encoding="ascii"
    )
    print(study["check"], study["time_error_ticks"])


if __name__ == "__main__":
    generate()
