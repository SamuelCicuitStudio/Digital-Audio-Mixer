# SPDX-License-Identifier: MIT
"""Prepare the optional diagram renderer without executing npm package scripts."""

import hashlib
import shutil
import subprocess
import tarfile

from diagrams import HERE, VERSION

SHA256 = "93492e4d609be83653a41c435f4cbd7e74419f7fa6b4fc90a8c983195f64af82"


def main():
    cache = HERE / ".cache"
    cache.mkdir(exist_ok=True)
    tarball = cache / (VERSION.replace("@", "-") + ".tgz")
    if not tarball.exists():
        npm = shutil.which("npm")
        if not npm:
            raise SystemExit(
                "Install npm or place " + tarball.name + " in " + str(cache)
            )
        subprocess.run(
            [npm, "pack", VERSION, "--ignore-scripts", "--silent"],
            cwd=cache,
            check=True,
        )
    if hashlib.sha256(tarball.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("Unexpected Mermaid archive digest")
    with tarfile.open(tarball) as archive:
        for name in ["package/dist/mermaid.min.js", "package/LICENSE"]:
            target = cache / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with archive.extractfile(name) as source:
                target.write_bytes(source.read())
    print("Prepared", VERSION)


if __name__ == "__main__":
    main()
