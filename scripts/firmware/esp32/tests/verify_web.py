# SPDX-License-Identifier: MIT
"""Check actual SPIFFS pages and optionally compare the Windows and Android builds."""
import argparse
import gzip
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/control-ui/tools"))
from console_bundle import package, sources


def unpack(image):
    """ESP-IDF 5.5.1 SPIFFS, 4 KiB blocks, 256-byte pages, one flat file."""
    if len(image) != 0x50000:
        raise ValueError("Expected 320 KiB")
    parts, size, owner = {}, None, None
    for start in range(0, len(image), 256):
        if start % 4096 == 0:  # object lookup page
            continue
        page = image[start:start + 256]
        oid, span, flags = struct.unpack_from("<HHB", page)
        if flags == 0xff:
            continue
        if owner is None:
            owner = oid & 0x7fff
        if oid & 0x7fff != owner:
            raise ValueError("Unexpected additional SPIFFS object")
        if flags == 0xf8:
            if span == 0:
                if size is not None or page[13:].split(b"\0", 1)[0] != b"/resources.bin":
                    raise ValueError("Unexpected object index")
                size = struct.unpack_from("<I", page, 8)[0]
        elif flags == 0xfc and span not in parts:
            parts[span] = page[5:]
        else:
            raise ValueError("Invalid or duplicate page")
    if not size or (size + 250) // 251 != len(parts):
        raise ValueError("Incomplete resource file")
    return b"".join(parts[i] for i in range(len(parts)))[:size]


def verify(build, flutter):
    entries, manifest, packed = package()
    if (build / "web/manifest.json").read_bytes() != manifest:
        raise ValueError("Mismatched asset manifest")
    for label in ("www_0", "www_1"):
        if unpack((build / (label + ".bin")).read_bytes()) != packed:
            raise ValueError("SPIFFS payload mismatch " + label)
    original = {name: content for name, _, content in sources()}
    for item in entries:
        start = item["offset"]
        blob = packed[start:start + item["length"]]
        if item["encoding"] == "gzip":
            blob = gzip.decompress(blob)
        if blob != original[item["path"]]:
            raise ValueError("Resource mismatch " + item["path"])
    if flutter:
        windows = flutter / "windows/x64/runner/Release/data/flutter_assets/bundle/console"
        with ZipFile(flutter / "app/outputs/flutter-apk/app-release.apk") as apk:
            for name, expected in original.items():
                if (windows / name).read_bytes() != expected:
                    raise ValueError("Windows mismatch " + name)
                if apk.read("assets/flutter_assets/bundle/console/" + name) != expected:
                    raise ValueError("Android mismatch " + name)
    print("PASS", len(entries), "assets,", len(packed), "bytes, both SPIFFS images",
          "and packaged Android + Windows" if flutter else "")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("--flutter", type=Path)
    args = cli.parse_args()
    verify(args.build, args.flutter)
