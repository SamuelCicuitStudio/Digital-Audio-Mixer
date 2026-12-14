# SPDX-License-Identifier: MIT
"""Golden Ethernet frames, independent of the FPGA packetizer."""

from struct import pack, unpack
from zlib import crc32

DEVICE = bytes.fromhex("020000000001")
HOST = bytes.fromhex("020000000002")
LOCAL = bytes((192, 0, 2, 1))
REMOTE = bytes((192, 0, 2, 2))
PORT = 40112


def checksum(body):
    data = body + bytes(len(body) % 2)
    total = sum(unpack(f">{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return ~total & 65535


def wire(frame):
    frame = frame.ljust(60, b"\0")
    return b"\x55" * 7 + b"\xd5" + frame + pack("<I", crc32(frame))


def ethernet(packet, fragment=0x4000):
    payload = packet.pack()
    device = packet.stream == 1
    src, dst = (LOCAL, REMOTE) if device else (REMOTE, LOCAL)
    layer2 = (HOST + DEVICE if device else DEVICE + HOST) + b"\x08\0"
    udp = pack(">HHHH", PORT, PORT, 8 + len(payload), 0)
    pseudo = src + dst + pack(">HH", 17, len(udp) + len(payload))
    crc = checksum(pseudo + udp + payload) or 65535
    body = udp[:6] + pack(">H", crc) + payload
    ip = (
        pack(
            ">BBHHHBBH",
            69,
            0,
            len(body) + 20,
            packet.sequence & 65535,
            fragment,
            64,
            17,
            0,
        )
        + src
        + dst
    )
    ip = ip[:10] + pack(">H", checksum(ip)) + ip[12:]
    return wire(layer2 + ip + body)


def management():
    return wire(
        b"\xff" * 6
        + HOST
        + bytes.fromhex("08060001080006040001")
        + HOST
        + REMOTE
        + b"\0" * 6
        + LOCAL
    )
