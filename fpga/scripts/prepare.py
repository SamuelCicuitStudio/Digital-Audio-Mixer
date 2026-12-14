# SPDX-License-Identifier: MIT
"""Generate the inputs in the shared folder before running the guest toolchain."""

import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for arguments in (
    ["-m", "unittest", "discover", "-s", "tests/regression", "-v"],
    ["tests/vectors/generate.py"],
    ["scripts/budget.py"],
):
    subprocess.run([sys.executable, *arguments], cwd=root, check=True)
