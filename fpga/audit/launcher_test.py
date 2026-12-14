# SPDX-License-Identifier: MIT
"""Check Bash control flow with stub tools and optionally replay a real ISE report."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from summarize import field, results

STUB = r"""#!/bin/bash
set -eu
tool=${0##*/}
echo "$tool $*" >> "$CALLS"
case "$tool" in
    getconf) echo "$ONLINE";;
    map)
        echo "Slice LUTs stub" > mapped.mrp
        echo "placement" > mapped.ncd
        echo "constraints" > design.pcf;;
    par)
        cp mapped.ncd routed.ncd
        echo 'Intermediate status: 12559 unrouted' > routed.par
        if [ "$CASE" != interrupted ]; then
            echo 'All signals are completely routed.' >> routed.par
        fi
        if [ "$CASE" = empty ]; then : >routed.ncd; fi;;
    trce)
        echo 'TS_core_clk' >timing.twr
        echo 'All constraints were met.' >>timing.twr
        echo "Timing errors: $ERRORS  Score: 0" >>timing.twr
        if [ "$CASE" != truncated ]; then echo 'Analysis completed' >>timing.twr; fi;;
esac
"""


@unittest.skipUnless(os.name == "posix", "Run from Linux or WSL with Bash")
class LauncherTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        tools = self.root / "tools"
        tools.mkdir()
        for program in ("xst", "ngdbuild", "map", "par", "trce", "getconf"):
            path = tools / program
            path.write_text(STUB)
            path.chmod(0o700)
        for name in (
            "scripts/ise.sh",
            "scripts/ise_parallel.sh",
            "simulation/system.f",
        ):
            (self.root / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)
        self.calls = self.root / "calls"
        self.env = dict(os.environ)
        self.env.update(
            PATH=str(tools) + os.pathsep + self.env["PATH"],
            CALLS=str(self.calls),
            ONLINE="4",
            ERRORS="0",
            CASE="normal",
        )

    def launch(self, parallel=False, **changes):
        self.calls.write_text("")
        args = (
            ["scripts/ise_parallel.sh", "4"]
            if parallel
            else ["scripts/ise.sh", "system"]
        )
        result = subprocess.run(
            ["bash", *args],
            cwd=self.root,
            env=self.env | changes,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual("PASS implementation" in result.stdout, result.returncode == 0)
        return result.returncode, self.calls.read_text()

    def test_interrupted_router_returns_zero(self):
        for case in ("interrupted", "empty"):
            for parallel in (False, True):
                rc, calls = self.launch(parallel, CASE=case)
                self.assertEqual(rc, 1)
                self.assertIn("par ", calls)
                self.assertNotIn("trce ", calls)
        for folder in (self.root / "build").iterdir():
            for name in ("mapped.ncd", "design.pcf"):
                digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
                self.assertIn(f"{digest}  {name}", (folder / "map.sha256").read_text())

    def test_truncated_and_contradictory_timing(self):
        for fault in ({"CASE": "truncated"}, {"ERRORS": "1"}):
            rc, calls = self.launch(**fault)
            self.assertEqual(rc, 1)
            self.assertIn("trce ", calls)

    def test_parallelism_and_default(self):
        rc, calls = self.launch(True, ONLINE="1")
        self.assertEqual(rc, 2)
        self.assertNotIn("xst ", calls)
        rc, calls = self.launch(True)
        self.assertEqual(rc, 0)
        self.assertIn("map -mt 2 ", calls)
        self.assertIn("par -mt 4 ", calls)
        self.assertIn("-register_duplication on", calls)
        self.assertIn("trce -v 10 -u 10 -tsi interactions.tsi", calls)
        rc, calls = self.launch()
        self.assertEqual(rc, 0)
        self.assertNotIn("-mt ", calls)


@unittest.skipUnless(os.environ.get("ISE_PASS_DIR"), "Supply a passing ISE_PASS_DIR")
class ReportTest(unittest.TestCase):
    def test_corrupted_copies(self):
        original = Path(os.environ["ISE_PASS_DIR"])
        top = field(
            r"Top Module Name\s+:\s+(\S+)",
            (original / "design.syr").read_text(errors="replace"),
        )
        self.assertEqual(results(original, top)["timing_errors"], 0)
        timing = (original / "timing.twr").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for name in ("design.syr", "mapped.mrp", "routed.par"):
                shutil.copyfile(original / name, copy / name)
            for damaged in (
                timing.partition(b"Analysis completed")[0],
                timing.replace(b"Timing errors: 0", b"Timing errors: 1"),
            ):
                self.assertNotEqual(timing, damaged)
                (copy / "timing.twr").write_bytes(damaged)
                with self.assertRaises(ValueError):
                    results(copy, top)


if __name__ == "__main__":
    unittest.main()
