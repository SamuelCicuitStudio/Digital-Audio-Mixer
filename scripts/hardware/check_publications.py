# SPDX-License-Identifier: MIT
"""Detect stale KiCad review and release files without trusting export timestamps."""
from hashlib import sha256
import json
from pathlib import Path

HW = Path(__file__).resolve().parents[2] / "hardware"


def read(path):
    return json.loads(path.read_bytes())


def check(board):
    review = board / "review"
    handoff = board / "handoff"
    manifest = read(review / "review-manifest.json")
    release = read(handoff / "review.json")
    report = read(board / "report.json")
    proof = read(review / "publication-report.json")
    target = read(HW / "source" / ("BETTY-" + board.name + ".json"))
    errors = set()

    def verify(folder, entries):
        for name, expected in entries.items():
            if name == "designerNotes":
                continue
            path = (folder / name).resolve()
            if not path.is_relative_to(board) or not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
                errors.add(f"{folder.name}/{name}")

    hashes = manifest["fingerprints"]
    summary = read(board / "summary.json")
    verify(board, {"source.json": summary["sourceSHA256"]})
    # A self-consistent publication may still be stale after a same-revision edit.
    if read(board / "source.json") != target:
        errors.add("published source differs from authored project")
    if set(hashes["native"]) != set(report["drawingSHA256"]):
        errors.add("inconsistent native drawing inventory")
    if manifest["sourceSheets"] != len(report["sheets"]):
        errors.add("review sheet count")
    if summary["visibility"]["paper"] != [sheet["paper"] for sheet in report["sheets"]]:
        errors.add("paper schedule")
    verify(board, hashes["native"])
    verify(board, report["drawingSHA256"])
    verify(board, release["sources"])
    verify(board, {"netlist.xml": hashes["netlist"]})
    verify(review, {manifest["sourcePDF"]: hashes["pdf"]})
    verify(review, proof["artifacts"])
    verify(handoff, release["artifacts"])
    for folder, doc in [(board, report), (review, proof), (handoff, release)]:
        graphs = doc.get("diagrams") or {}
        if graphs.get("pdf"):
            verify(folder, {graphs[k]: graphs[k + "SHA256"] for k in ("pdf", "audit")})
            verify(board, {"netlist.xml": graphs["netlistSHA256"][manifest["project"]]})
    if manifest["revision"] != target["revision"]:
        errors.add(f"export {manifest['revision']} vs target {target['revision']}")
    if not {"detail-views.pdf", "review-manifest.json"} <= proof["artifacts"].keys():
        errors.add("review evidence missing")
    return sorted(errors)


if __name__ == "__main__":
    failures = 0
    for source in sorted((HW / "source").glob("BETTY-*.json")):
        board = HW / "studio" / source.stem.removeprefix("BETTY-")
        try:
            problems = check(board)
        except (OSError, ValueError, KeyError) as exc:
            problems = [str(exc)]
        failures += bool(problems)
        print(board.name, ", ".join(problems) if problems else "current against native files")
    raise SystemExit(int(bool(failures)))
