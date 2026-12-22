# SPDX-License-Identifier: MIT
"""Build and compare the offline app tree and firmware web resources."""
import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")
FOLDERS = ("css", "js", "assets/brand", "assets/fonts", "assets/icons")
MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
}


def sources():
    paths = [ROOT / "index.html"]
    for folder in FOLDERS:
        base = ROOT / folder
        if not base.is_dir():
            raise ValueError(f"Missing UI folder {base}")
        paths.extend(p for p in base.rglob("*") if p.is_file())
    for path in sorted(paths, key=lambda p: p.as_posix()):
        if path.is_symlink() or ROOT not in path.resolve().parents:
            raise ValueError(f"Unexpected UI link {path}")
        mime = "text/plain; charset=utf-8" if path.name == "LICENSE" else MIME[path.suffix]
        yield path.relative_to(ROOT).as_posix(), mime, path.read_bytes()


def package():
    entries, data = [], bytearray()
    for name, mime, content in sources():
        packed = gzip.compress(content, compresslevel=9, mtime=0)
        # Fix the gzip OS byte for reproducible output on Python 3.11/3.12.
        packed = packed[:9] + b"\xff" + packed[10:]
        smaller = len(packed) < len(content)
        payload = packed if smaller else content
        entries.append(dict(path=name, type=mime, size=len(content),
                            sha256=sha256(content).hexdigest(), offset=len(data),
                            length=len(payload), encoding="gzip" if smaller else "identity"))
        data.extend(payload)
    table = json.dumps(dict(version=1, files=entries), separators=(",", ":")).encode() + b"\n"
    return entries, table, bytes(data)


def check(destination, entries, table, data):
    if (destination / "manifest.json").read_bytes() != table:
        raise ValueError("Manifest differs from current console")
    blob = (destination / "resources.bin").read_bytes()
    if blob != data:
        raise ValueError("Firmware bundle differs from current console")
    root = destination / "console"
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != {e["path"] for e in entries}:
        raise ValueError("Missing or unexpected installed app assets")
    for entry in entries:
        start = entry["offset"]
        payload = blob[start:start + entry["length"]]
        if entry["encoding"] == "gzip":
            payload = gzip.decompress(payload)
        name = entry["path"]
        if (len(payload) != entry["size"] or sha256(payload).hexdigest() != entry["sha256"]
                or (root / name).read_bytes() != payload):
            raise ValueError(f"Asset mismatch {name}")


def build(destination):
    """Stage a clean app copy and one indexed, compressed resource blob."""
    destination = destination.resolve()
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("Use a build directory outside control-ui")
    entries, table, data = package()
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "manifest.json").write_bytes(table)
    (destination / "resources.bin").write_bytes(data)
    for name, _, content in sources():
        target = destination / "console" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    check(destination, entries, table, data)
    return entries, table, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--out", type=Path, help="new build directory")
    dest.add_argument("--check", type=Path, help="verify an existing build")
    args = parser.parse_args()
    destination = (args.out or args.check).resolve()
    if args.out:
        entries, table, data = build(destination)
    else:
        entries, table, data = package()
        check(destination, entries, table, data)
    print(f"Verified {len(entries)} files. Raw {sum(e['size'] for e in entries)} bytes, "
          f"packed {len(data)}, manifest {len(table)}, together {len(data) + len(table)}.")


if __name__ == "__main__":
    main()
