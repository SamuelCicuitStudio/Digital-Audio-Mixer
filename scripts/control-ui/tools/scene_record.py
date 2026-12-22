# SPDX-License-Identifier: MIT
"""Read BETTY v1 records in the loopback gateway, independent of the JS encoder."""
import json
import zlib

MIME = "application/vnd.betty.scene.v1"
LIMIT = 524288


def decode_record(data):
    if not data or data[0] != 1 or len(data) > LIMIT:
        raise ValueError("Record version or size")
    inflater = zlib.decompressobj()
    raw = inflater.decompress(data[1:], LIMIT + 1)
    if not inflater.eof or inflater.unused_data or len(raw) > LIMIT:
        raise ValueError("Invalid compressed record")
    header, rows = raw.split(b"\n", 1)
    body = json.loads(header.decode("utf8"))
    scene = body["scene"]
    count = scene["count"]
    if (type(count) is not int or not 1 <= count <= 6 or len(scene["units"]) != count
            or any(len(unit["channels"]) != 12 for unit in scene["units"])):
        raise ValueError("Rack geometry")
    offset = 0
    for unit_index, unit in enumerate(scene["units"]):
        for channel in unit["channels"]:
            sends = channel["sends"]
            if isinstance(sends, list):
                if len(sends) != count * 12:
                    raise ValueError("Literal row length")
                continue
            if sends is None:
                row = rows[offset:offset + count * 18]
                if len(row) != count * 18:
                    raise ValueError("Truncated matrix")
                offset += len(row)
            elif type(sends) is int and sends == 0:
                row = bytes(count * 18)
            else:
                raise ValueError("Invalid matrix marker")
            channel["sends"] = []
            for j in range(count * 12):
                pos = j * 3 // 2
                bits = int.from_bytes(row[pos:pos+2], "little") >> (4 * (j % 2))
                word = (bits & 4095) ^ (1024 if j // 12 == unit_index else 3072)
                if word & 1023 > 900:
                    raise ValueError("Invalid level")
                channel["sends"].append(dict(level=((word & 1023)-800) / 10,
                                              pre=bool(word & 1024), raw=bool(word & 2048)))
    if offset != len(rows):
        raise ValueError("Trailing matrix data")
    return body
