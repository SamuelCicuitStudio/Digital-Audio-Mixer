# SPDX-License-Identifier: MIT
"""Check two independent HDL runs, their source list, vectors and optional routing."""

import argparse
import hashlib
import json
from pathlib import Path

from summarize import BUILD, PART, field, results

ROOT = BUILD.parent


def signature(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bench(run, name, engine):
    status = (run / "status.txt").read_text().splitlines()
    passed = [line for line in status if line.startswith("PASS " + name + " ")]
    log = (run / (name + ".log")).read_text(errors="replace")
    if len(passed) != 1 or passed[0] not in log or status[-1] != "PASS " + engine:
        raise ValueError(f"Missing {engine} result for {name}")
    if any(msg in log for msg in ("FAIL", "ERROR:", "FATAL:")):
        raise ValueError("Failed simulation")
    vectors = {}
    for source in (BUILD / "vectors").glob(name + ".*"):
        copy = run / source.name
        if signature(source) != signature(copy):
            raise ValueError("Stale " + source.name)
        vectors[source.name] = signature(copy)
    return {"result": passed[0], "vectors": vectors}


def serial_clocks(routed):
    """Require the independent TDM constraints to cover actual paths."""
    report = (routed / "timing.twr").read_text(errors="replace")
    summary = {}
    for name in ("converter_clk", "peer_clk"):
        header = "Timing constraint: TS_" + name + " ="
        group = report.split(header, 1)[-1].split("Timing constraint:", 1)[0]
        if header not in report or "20 ns HIGH 50%" not in group:
            raise ValueError("Missing serial constraint " + name)
        count = int(field(r"(\d+) paths analyzed", group))
        errors = int(field(r"(\d+) timing errors detected", group))
        if not count or errors:
            raise ValueError("Unverified " + name)
        summary[name] = {
            "paths": count,
            "period_ns": 20,
            "minimum_period_ns": float(field(r"Minimum period is\s+([\d.]+)ns", group)),
            "first_slack_ns": float(field(r"Slack:\s+([+\d.-]+)ns", group)),
        }
    return summary


def evidence(name, isim, iverilog, routed=None, study=None):
    data = bench(isim, name, "isim")
    if data != bench(iverilog, name, "iverilog"):
        raise ValueError("HDL runs disagree")
    manifest = ROOT / "simulation" / (name + ".f")
    files = [manifest, ROOT / "scripts" / "verify.sh", ROOT / "scripts" / "evidence.py"]
    files.extend(ROOT / line for line in manifest.read_text().splitlines() if line)
    generator = (
        ROOT / "tests" / "vectors" / (("system" if name == "linked" else name) + ".py")
    )
    if generator.is_file():
        files.append(generator)
    references = ROOT / "reference_models"
    if name in {"link", "lease", "chain"}:
        files.append(references / "link.py")
    elif name in {"network", "duplex"}:
        files.extend([references / "ethernet.py", references / "pc_peer.py"])
    else:
        files.extend(references.glob("**/*.py"))
    data.update(
        {
            "target": PART,
            "simulation": ["ISim", "Icarus Verilog"],
            "hardware_tested": False,
        }
    )
    if routed:
        data["implementation"] = results(routed, "betty_" + name)
        constraint = "probe.ucf"
        if name == "system":
            constraint = "system.ucf"
            data["implementation"]["serial_clocks"] = serial_clocks(routed)
        files.extend(
            [
                ROOT / "constraints" / "ise" / constraint,
                ROOT / "scripts" / "ise.sh",
                ROOT / "scripts" / "summarize.py",
            ]
        )
    if study:
        data["study"] = json.loads(study.read_bytes())
    data["source_sha256"] = {
        file.relative_to(ROOT).as_posix(): signature(file) for file in sorted(files)
    }
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("isim", type=Path)
    parser.add_argument("iverilog", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--routed", type=Path)
    parser.add_argument("--study", type=Path)
    args = parser.parse_args()
    record = evidence(args.name, args.isim, args.iverilog, args.routed, args.study)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(record, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(record["result"])
