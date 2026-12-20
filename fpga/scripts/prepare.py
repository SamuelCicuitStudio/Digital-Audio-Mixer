# SPDX-License-Identifier: MIT
"""Generate the inputs in the shared folder before running the guest toolchain."""

import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for arguments in (
    ["-m", "unittest", "discover", "-s", "tests/regression", "-v"],
    ["tests/vectors/generate.py"],
    ["tests/vectors/foundations.py"],
    ["tests/vectors/strip.py"],
    ["tests/vectors/fabric.py"],
    ["tests/vectors/usb_peer.py"],
    ["tests/vectors/link.py"],
    ["tests/vectors/network.py"],
    ["tests/vectors/duplex.py"],
    ["tests/vectors/system.py"],
    ["tests/vectors/mono.py"],
    ["tests/vectors/live.py"],
    ["scripts/budget.py"],
    ["scripts/precision.py"],
):
    subprocess.run([sys.executable, *arguments], cwd=root, check=True)
