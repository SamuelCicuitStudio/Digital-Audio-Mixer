# SPDX-License-Identifier: MIT
"""A pair of local UDP endpoints with a deterministic multichannel PCM pattern."""

import argparse
import socket
import struct
from dataclasses import dataclass

HEADER = struct.Struct(">2sBBIIQBBH")
RATES = (48000, 96000, 192000)
MASK = 0xFFFFFFFF
TIME_MASK = (1 << 64) - 1


@dataclass(frozen=True)
class Packet:
    stream: int
    generation: int
    sequence: int
    sample: int
    rate: int
    channels: int
    pcm: tuple

    def pack(self):
        if (
            self.stream not in (1, 2)
            or not 1 <= self.channels <= 84
            or not self.pcm
            or len(self.pcm) % self.channels
        ):
            raise ValueError("Invalid stream layout")
        head = HEADER.pack(
            b"BP",
            1,
            self.stream,
            self.generation,
            self.sequence,
            self.sample,
            RATES.index(self.rate),
            self.channels,
            len(self.pcm) // self.channels,
        )
        body = b"".join(struct.pack(">i", x * 256) for x in self.pcm)
        if len(head) + len(body) > 1472:
            raise ValueError("MTU exceeded")
        return head + body

    @classmethod
    def read(cls, payload):
        if not HEADER.size <= len(payload) <= 1472:
            raise ValueError("Length")
        magic, v, s, g, q, t, r, c, f = HEADER.unpack_from(payload)
        if (
            (magic, v) != (b"BP", 1)
            or s not in (1, 2)
            or r >= 3
            or not 1 <= c <= 84
            or not f
            or len(payload) != 24 + c * f * 4
        ):
            raise ValueError("Header")
        audio = struct.unpack_from(f">{c * f}i", payload, 24)
        if any(x & 255 for x in audio):
            raise ValueError("Unaligned PCM")
        return cls(s, g, q, t, RATES[r], c, tuple(x >> 8 for x in audio))


def pattern(stream, seq, rate, channels):
    def value(i):
        return ((stream * 631337 + seq * 41237 + i * 3181) & 0xFFFFFF) - 8388608

    return Packet(
        stream,
        7,
        seq & MASK,
        seq,
        rate,
        channels,
        tuple(value(i) for i in range(channels)),
    )


class Playout:
    def __init__(self, rate, channels, start, depth=4):
        if not 1 <= depth <= 1024 or not 0 <= start <= TIME_MASK:
            raise ValueError("Invalid playout window")
        self.queue = {}
        self.rate = rate
        self.channels = channels
        self.cursor = start
        self.depth = depth
        self.high = self.lost = self.refused = 0

    def insert(self, pkt):
        key = pkt.sample
        if (
            (
                pkt.stream,
                pkt.generation,
                pkt.rate,
                pkt.channels,
                len(pkt.pcm),
                pkt.sequence,
            )
            != (2, 7, self.rate, self.channels, self.channels, key & MASK)
            or key in self.queue
            or not 0 <= key <= TIME_MASK
            or (key - self.cursor) & TIME_MASK >= self.depth
        ):
            self.refused += 1
            return False
        self.queue[key] = pkt.pcm
        self.high = max(self.high, len(self.queue))
        return True

    def play(self):
        pcm = self.queue.pop(self.cursor, None)
        self.cursor = (self.cursor + 1) & TIME_MASK
        if pcm is None:
            self.lost += 1
            return (0,) * self.channels
        return pcm


def loopback(rate=96000, channels=72, frames=128):
    with (
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as pc,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as mixer,
    ):
        for sock in (pc, mixer):
            sock.bind(("127.0.0.1", 0))
            sock.settimeout(2)
        for n in range(frames):
            playback = pattern(2, n, rate, channels)
            capture = pattern(1, n, rate, channels)
            pc.sendto(playback.pack(), mixer.getsockname())
            mixer.sendto(capture.pack(), pc.getsockname())
            for receiver, expected in ((pc, capture), (mixer, playback)):
                if Packet.read(receiver.recv(2048)) != expected:
                    raise ValueError(f"Audio mismatch at sample {n}")
    return 2 * frames


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rate", type=int, choices=RATES, default=96000)
    p.add_argument("--channels", type=int, choices=range(1, 85), default=72)
    p.add_argument("--frames", type=int, default=128)
    args = p.parse_args()
    if args.frames < 1:
        p.error("Positive frame count required")
    print(
        "PASS UDP loopback datagrams", loopback(args.rate, args.channels, args.frames)
    )
