# SPDX-License-Identifier: MIT
"""Check trace equivalence under an earlier capture, without changing the reference."""

import hashlib
import json
import sys
from pathlib import Path


def sha(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def compare(folder, eq_path):
    target = Path("reports/audit/line-dsp-T.json")
    original = json.loads(target.read_text())
    new = json.loads(eq_path.read_text())
    (candidate,) = [
        row
        for row in new["cases"]
        if row["max_bells"] == 8 and row["wet_capture_phase"] == 206
    ]
    if candidate["peak_cycles"] != 592:
        raise ValueError(candidate)
    seen = {}
    for line in (folder / "sources").read_text().splitlines():
        digest, path = line.split()
        if path in seen or digest != sha(path):
            raise ValueError(path)
        seen[path] = digest
    source = "rtl/mixer/system_mixer.v"
    files = (folder / "files.f").read_text().splitlines()
    rtl = [
        p
        for p in Path("simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    ]
    for ref, local in zip(rtl, files, strict=True):
        if original["sha256"][ref] != sha(ref):
            raise ValueError(ref)
        if ref == source:
            if seen[local] != candidate["fixture"]["system_mixer.v"]:
                raise ValueError(local)
        elif ref != local or seen[local] != original["sha256"][ref]:
            raise ValueError(local)
    for file, digest in original["files"].items():
        if sha(folder / ("baseline.v" if file == "tb_line_dsp.v" else file)) != digest:
            raise ValueError(file)
    old = (folder / "baseline.v").read_bytes()
    needle = b"maximum[u]!==616"
    if (
        old.count(needle) != 1
        or old.replace(needle, b"maximum[u]!==592")
        != (folder / "tb_line_dsp.v").read_bytes()
    ):
        raise ValueError("changed fixture")
    log = (folder / "run.log").read_text().splitlines()
    expected = [s.replace("peak=616", "peak=592") for s in original["traces"]]
    if log[: len(expected)] != expected or any(
        "FAIL" in s or "ERROR" in s for s in log
    ):
        raise ValueError(log)
    rows = (folder / "strip.log").read_text().splitlines()
    if len(rows) != 6 * 76 * 9 or len(rows) * 12 != original["wet_and_gain_checks"]:
        raise ValueError("partial six-mixer run")
    return {
        "scope": "Scratch eight-band mixer with wet capture at 206. Identical launch PCM, processed PCM, gains and DAC snapshots to the previous six-system fixture. Other cycles, status and physical timing are outside this comparison.",
        "simulator": (folder / "version").read_text().strip(),
        "reference": str(target.as_posix()),
        "reference_sha256": sha(target),
        "schedule_report_sha256": sha(eq_path),
        "candidate_mixer_sha256": candidate["fixture"]["system_mixer.v"],
        "fixture_sha256": sha(folder / "tb_line_dsp.v"),
        "runner_sha256": seen["audit/eq_line.sh"],
        "reader_sha256": sha(__file__),
        "same_trace_sha256": sha(folder / "strip.log"),
        "same_unit_frames": len(rows),
        "same_pcm_and_gain_pairs": len(rows) * 12,
        "observations": expected,
    }


if __name__ == "__main__":
    data = compare(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS", data["same_unit_frames"], "identical snapshots")
