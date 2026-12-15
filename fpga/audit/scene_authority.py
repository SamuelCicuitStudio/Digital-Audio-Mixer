# SPDX-License-Identifier: MIT
"""Challenge the previous and current scene controllers with identical tests."""

import io
import json
import sys
import unittest
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

from scene_ready import baseline, sha

sys.path.insert(0, str(Path("tests/regression").resolve()))
import test_scene_authority as suite


def evaluate(module):
    verdict = {}
    with (
        patch.object(suite, "SceneSession", module.SceneSession),
        patch.object(suite, "Report", module.Report),
    ):
        for name in unittest.defaultTestLoader.getTestCaseNames(suite.SceneAuthority):
            test = suite.SceneAuthority(name)
            run = unittest.TextTestRunner(stream=io.StringIO()).run(test)
            if run.testsRun != 1 or run.skipped:
                raise ValueError(name)
            verdict[name] = "pass" if run.wasSuccessful() else "fail"
    return verdict


def compare(folder):
    before = evaluate(baseline(folder))
    after = evaluate(import_module("scene_session"))
    if (
        len(before) != 9
        or set(before.values()) != {"fail"}
        or set(after.values()) != {"pass"}
    ):
        raise ValueError((before, after))
    return {
        "scope": "Controller model only. A watchdog thread invalidates during iteration. No device transport or gate timing.",
        "before": before,
        "after": after,
        "before_sha256": sha(folder / "before.py"),
        "sources": {
            p: sha(Path(p))
            for p in (
                "reference_models/scene_session.py",
                "reference_models/control.py",
                "reference_models/fixed_point/fabric.py",
                "tests/regression/test_scene_authority.py",
                "audit/scene_ready.py",
                "audit/scene_authority.py",
            )
        },
    }


if __name__ == "__main__":
    result = compare(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS nine controller regressions reproduced and corrected")
