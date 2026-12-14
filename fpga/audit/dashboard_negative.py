# SPDX-License-Identifier: MIT
"""Check that mismatched simulation, timing and coverage inputs are rejected."""

import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from dashboard import generate

source = Path("reports/audit")
record = json.loads((source / "dashboard.json").read_bytes())
with TemporaryDirectory() as tmp:
    work = Path(tmp) / "audit"
    work.mkdir()
    for f in record["records_sha256"]:
        (work / f).parent.mkdir(exist_ok=True)
        copyfile(source / f, work / f)
    if record != generate(work):
        raise ValueError("inconsistent baseline")
    for filename, keys, value in [
        ("roster-T.json", ["rows", 4, "units"], 5),
        ("roster-T.json", ["totals", "capture_frames"], 14440),
        ("synthesis-T.json", ["sources_sha256", "rtl/top/betty_system.v"], "bad"),
        ("../implementation/S028T-regression.json", ["traces", 2], "missing"),
        ("line-dsp-T.json", ["processed_flex_checks"], 9359),
        ("soak-T.json", ["input_strip_jobs"], 0),
    ]:
        data = json.loads((source / filename).read_bytes())
        item = data
        for k in keys[:-1]:
            item = item[k]
        item[keys[-1]] = value
        (work / filename).write_text(json.dumps(data))
        try:
            generate(work)
        except ValueError as e:
            print("Rejected", e)
        else:
            raise AssertionError(filename)
        copyfile(source / filename, work / filename)
