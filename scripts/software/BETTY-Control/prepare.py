# SPDX-License-Identifier: MIT
"""Refresh only the generated Flutter assets. Never edit control-ui."""
from pathlib import Path
import sys

APP = (Path(__file__).resolve().parents[3] / "software/BETTY-Control")
sys.path.insert(0, str(APP.parents[1] / "scripts/control-ui/tools"))
from console_bundle import build, check, package, sources  # noqa: E402


def prepare():
    out = APP / "bundle"
    if not out.exists():
        build(out)
    else:
        if out.resolve() != out or not (out / "manifest.json").is_file():
            raise ValueError("Expected the generated bundle directory")
        entries, table, blob = package()
        files = {"resources.bin": blob, "manifest.json": table}
        files.update(("console/" + name, data) for name, _, data in sources())
        for file in out.rglob("*"):
            if file.is_symlink() or file.resolve() != file:
                raise ValueError(f"Unexpected linked asset {file}")
            if file.is_file() and file.relative_to(out).as_posix() not in files:
                raise ValueError(f"Unexpected file {file}. Move it outside the generated bundle.")
        for name, contents in files.items():
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.read_bytes() != contents:
                target.write_bytes(contents)
        check(out, entries, table, blob)
    print("Verified BETTY Control assets against control-ui")


if __name__ == "__main__":
    prepare()
