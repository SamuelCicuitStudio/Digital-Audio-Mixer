# SPDX-License-Identifier: MIT
"""Review an ISE terminal regression, without exporting workstation or license data."""

import hashlib
import json
import re
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build"
PART = "xc7a200t-2-fbg484"


def field(pattern, source):
    match = re.search(pattern, source, flags=re.MULTILINE)
    if not match:
        raise ValueError(f"Missing report field matching {pattern}")
    return match.group(1)


def results(directory, top):
    def report(filename):
        return (directory / filename).read_text(errors="replace")

    xst, mapped = report("design.syr"), report("mapped.mrp")
    par, timing = report("routed.par"), report("timing.twr")
    if (
        field(r"Target Device\s+:\s+(\S+)", xst) != PART
        or field(r"Top Module Name\s+:\s+(\S+)", xst) != top
    ):
        raise ValueError("Unexpected target or top")
    if (
        "All signals are completely routed." not in par
        or "All constraints were met." not in timing
        or not re.search(r"^Analysis completed\b", timing, re.MULTILINE)
        or int(field(r"^Timing errors:\s+(\d+)\b", timing))
    ):
        raise ValueError("Incomplete routing, incomplete timing or failed constraints")
    core = timing.split("Timing constraint: TS_core_clk =", 1)[-1].split(
        "Timing constraint:", 1
    )[0]
    if "TS_core_clk =" not in timing or "8 ns HIGH 50%" not in core:
        raise ValueError("Unexpected clock specification")
    paths = int(field(r"(\d+) paths analyzed", core))
    if not paths or int(field(r"(\d+) timing errors detected", core)):
        raise ValueError("Empty or failing clock group")
    resources = (
        "Slice Registers",
        "Slice LUTs",
        "DSP48E1s",
        "bonded IOBs",
        "RAMB36E1/FIFO36E1s",
        "RAMB18E1/FIFO18E1s",
        "BUFG/BUFGCTRLs",
        "MMCME2_ADVs",
        "PLLE2_ADVs",
    )
    return {
        "xst_errors": int(field(r"Number of errors\s*:\s*(\d+)", xst)),
        "xst_warnings": int(field(r"Number of warnings\s*:\s*(\d+)", xst)),
        "map_warnings": int(field(r"Number of warnings:\s*(\d+)", mapped)),
        "mapped": {
            key: int(
                field(r"Number of " + key + r":\s*([\d,]+)\s+out of", mapped).replace(
                    ",", ""
                )
            )
            for key in resources
        },
        "clock_ns": 8,
        "hold_slack_ns": float(field(r"\|\s*HOLD\s*\|\s*([+\d.-]+)ns", par)),
        "paths_checked": paths,
        "timing_errors": 0,
        "minimum_period_ns": float(field(r"Minimum period is\s+([\d.]+)ns", core)),
        "first_setup_slack_ns": float(field(r"Slack:\s+([+\d.-]+)ns", core)),
        "source": field(r"Source:\s+(\S+)", core),
        "destination": field(r"Destination:\s+(\S+)", core),
        "external_io_constrained": False,
    }


def summarize(log):
    run = log.read_text(errors="replace")
    if "FAIL" in run or not run.rstrip().endswith("PASS regression"):
        raise ValueError("Incomplete or failed run")
    sim = BUILD / field(r"Simulation in .*/(isim\.\w+)", run)
    summary = {
        "target": PART,
        "tool": "ISE 14.7",
        "board_tested": False,
        "simulation": (sim / "status.txt").read_text().splitlines(),
        "stimulus": json.loads((sim / "vectors.json").read_text()),
    }
    summary["phase1_vectors"] = json.loads((sim / "phase1.json").read_text())
    for top in ("betty_probe", "betty_dsp_probe", "betty_foundations"):
        folder = field(r"ISE " + PART + " " + top + r" in .*/([\w.]+)", run)
        summary[top] = results(BUILD / folder, top)
    return summary


def export(summary, output):
    """Publish only portable measurements and input hashes, never native logs."""
    inputs = [
        *BUILD.parent.glob("rtl/**/*.v"),
        *BUILD.parent.glob("simulation/**/*.v"),
        *BUILD.parent.glob("constraints/ise/*.ucf"),
        *BUILD.parent.glob("scripts/*.sh"),
        *BUILD.parent.glob("reference_models/**/*.py"),
        *BUILD.parent.glob("tests/vectors/*.py"),
        *BUILD.parent.glob("scripts/*.py"),
        *BUILD.parent.glob("tests/regression/*.py"),
    ]
    summary["source_sha256"] = {
        item.relative_to(BUILD.parent).as_posix(): hashlib.sha256(
            item.read_bytes()
        ).hexdigest()
        for item in sorted(inputs)
    }
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(
        json.dumps(summary, indent=2) + "\n", encoding="ascii", newline="\n"
    )


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(
            "Usage: python scripts/summarize.py build/regression.XXXXXX [report.json]"
        )
    data = summarize(Path(sys.argv[1]))
    if len(sys.argv) == 3:
        export(data, Path(sys.argv[2]))
    else:
        print(json.dumps(data, indent=2))
