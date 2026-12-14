# SPDX-License-Identifier: MIT
"""Generate local simulation vectors for the 72-channel receive profile."""

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference_models"))
from ethernet import HOST, checksum, ethernet, management, wire
from pc_peer import pattern


def altered(golden, position, byte):
    frame = bytearray(golden[8:-4])
    frame[position] = byte
    frame[40:42] = bytes(2)
    check = checksum(frame[26:34] + bytes([0, 17]) + frame[38:40] + frame[34:]) or 65535
    frame[40:42] = check.to_bytes(2, "big")
    return wire(bytes(frame))


def cases():
    p = pattern(2, 3, 96000, 72)
    golden = ethernet(p)
    yield 1, golden
    for x in [
        replace(p, sequence=5),
        replace(p, generation=8),
        replace(p, rate=48000),
        replace(p, stream=1),
        pattern(2, 3, 96000, 12),
    ]:
        yield 2, ethernet(x)
    for pos, byte in [(44, 2), (45, 3), (62, 4), (63, 71), (65, 0), (69, 1), (353, 1)]:
        yield 2, altered(golden, pos, byte)
    yield 2, ethernet(p, fragment=0)
    yield 2, wire(golden[8:-5])
    yield 2, wire(golden[8:-4] + bytes(1))
    yield 2, golden[:-1] + bytes([golden[-1] ^ 1])
    yield 2, golden[:58]
    yield 2, wire(bytes(4200))
    yield 3, wire(HOST + bytes(251))
    yield 0, management()
    for _ in range(128):
        yield 3, management()
        yield 1, golden


if __name__ == "__main__":
    with Path("cases.hex").open("w", encoding="ascii", newline="\n") as file:
        file.writelines(
            f"{result:x} {len(record):x} " + record.hex(" ") + "\n"
            for result, record in cases()
        )
