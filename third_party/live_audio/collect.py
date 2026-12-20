# SPDX-License-Identifier: MIT
"""Fetch pinned public reference files, or verify local copies offline. Never builds them."""
import argparse
from fnmatch import fnmatchcase
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from time import sleep
from urllib.request import Request, urlopen
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
INDEX = BASE / "references.json"
EXT = set((".v .sv .vh .svh .vhd .vhdl .pd .m .py .xdc .sdc .qsf .tcl .do .h .c "
           ".cpp .cc .hpp .ino .md .rst .txt .ipynb .coe .mem .mif .hex .xci .vho "
           ".in .am .ac .cmake .sh .json .yaml .yml .toml .csv .xml .rpt .qip .sby").split())
SKIP = set(".github .git build build_outputs output_files db incremental_db ip_user_files "
           "xsim.dir __pycache__ .venv node_modules .xil .vscode".split())


def digest(data):
    return sha256(data).hexdigest()


def download(url, limit):
    if not url.startswith(("https://raw.githubusercontent.com/", "https://codeload.github.com/",
                           "https://api.crossref.org/works/",
                           "https://opencpi.gitlab.io/", "https://researchers.mq.edu.au/",
                           "https://www.iro.umontreal.ca/")):
        raise ValueError(url)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "BETTY-reference-reader"}), timeout=65) as response:
                payload = response.read(limit + 1)
            break
        except OSError:
            if attempt == 2:
                raise
            sleep(2)
    if not payload or len(payload) > limit:
        raise ValueError("Invalid size " + url)
    return payload


def allowed(name):
    path = PurePosixPath(name)
    if any(part.lower() in SKIP or part.endswith((".cache", ".runs", ".sim", ".gen"))
           for part in path.parts):
        return False
    return (path.suffix.lower() in EXT or
            path.name.lower().startswith(("license", "readme", "copying", "notice", "authors", "makefile")))


def files(entry):
    if "url" in entry:
        data = download(entry["url"], 8 << 20)
        if entry["name"].endswith(".pdf") and not data.startswith(b"%PDF"):
            raise ValueError("Expected PDF")
        if entry["name"].endswith(".png") and not data.startswith(b"\x89PNG"):
            raise ValueError("Expected PNG")
        yield entry["name"], data
        return
    project, rev = entry["project"], entry["commit"]
    if not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError(rev)
    if "selected" in entry:
        from urllib.parse import quote
        for name in entry["selected"]:
            url = f"https://raw.githubusercontent.com/{project}/{rev}/{quote(name)}"
            yield name, download(url, 2 << 20)
        return
    archive = download(f"https://codeload.github.com/{project}/zip/{rev}", 98 << 20)
    with ZipFile(BytesIO(archive)) as z:
        total = 0
        for info in z.infolist():
            name = info.filename.partition("/")[2]
            faust = project == "Dhwaani/In-CarCommunication" and name.endswith((".lib", ".dsp"))
            if info.is_dir() or not (allowed(name) or faust) or info.file_size > 2 << 20:
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                continue
            total += info.file_size
            if total > 64 << 20:
                raise ValueError("Unpacked source limit exceeded")
            data = z.read(info)
            if b"\0" not in data[:1024]:
                yield name, data


def fingerprint(items):
    manifest = "".join(digest(data)+"  "+name+"\n" for name, data in sorted(items.items()))
    return {"files": len(items), "bytes": sum(map(len,items.values())), "sha256": digest(manifest.encode())}


def published(entry, items):
    return {p: data for p, data in items.items()
            if any(fnmatchcase(p, glob) for glob in entry.get("publish", []))}


def process(entry, fetch, record, public_only=False):
    base = BASE / ("reading" if "url" in entry else "sources") / entry["folder"]
    if not re.fullmatch("[A-Za-z0-9_-]+", entry["folder"]) or not base.resolve().is_relative_to(BASE):
        raise ValueError(base)
    if base.exists() and any(p.is_symlink() for p in base.rglob("*")):
        raise ValueError("Symlink in reference tree")
    items = {p.relative_to(base).as_posix(): p.read_bytes()
             for p in base.rglob("*") if p.is_file()}
    if public_only:
        if entry.get("publish"):
            assert fingerprint(published(entry, items)) == entry["published"], entry["folder"]
            print(entry["folder"], entry["published"]["files"], "published files checked")
        return
    if fetch and (not items or fingerprint(items) != entry.get("content")):
        local = items
        items = dict(files(entry))
        if not items or len({n.casefold() for n in items}) != len(items):
            raise ValueError("Missing or ambiguous file names")
        for name in items:
            path = base / name
            if (not path.resolve().is_relative_to(base.resolve()) or "\\" in name or ":" in name
                    or ".." in PurePosixPath(name).parts or path.is_reserved()):
                raise ValueError(name)
        if ("content" in entry or not record) and fingerprint(items) != entry["content"]:
            raise ValueError("Upstream content has changed")
        if any(items.get(p) != data for p, data in local.items()):
            raise ValueError("Local changes, refusing to replace files")
        for name, data in items.items():
            if name in local:
                continue
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
    if not items:
        raise FileNotFoundError(f"{base} missing. Run with --fetch")
    result = fingerprint(items)
    if record and "content" not in entry:
        entry["content"] = result
    if result != entry["content"]:
        raise ValueError("Unexpected files or checksum difference")
    if entry.get("publish"):
        selected = published(entry, items)
        if not any(p.startswith(("LICENSE", "COPYING")) for p in selected):
            raise ValueError("Missing upstream license")
        if record and "published" not in entry:
            entry["published"] = fingerprint(selected)
        if fingerprint(selected) != entry["published"]:
            raise ValueError("Published selection changed")
    print(entry["folder"], result["files"], "files", result["bytes"], "bytes", flush=True)


if __name__ == "__main__":
    opts = argparse.ArgumentParser(description=__doc__)
    opts.add_argument("--fetch", action="store_true")
    opts.add_argument("--published", action="store_true", help="Check the files included in a clean clone")
    opts.add_argument("--record", action="store_true", help="Record initial checksums for new entries")
    opts.add_argument("--only", nargs="+")
    args = opts.parse_args()
    entries = json.loads(INDEX.read_text(encoding="utf8"))
    failed = []
    if args.only and set(args.only) - {e["folder"] for e in entries}:
        opts.error("Unknown project")
    for row in entries:
        if args.only and row["folder"] not in args.only:
            continue
        try:
            process(row, args.fetch, args.record, args.published)
        except Exception as exc:
            print(row["folder"], exc, flush=True)
            failed.append(row["folder"])
    if args.record:
        INDEX.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf8")
    if failed:
        raise SystemExit("Missing or changed " + ", ".join(failed))
