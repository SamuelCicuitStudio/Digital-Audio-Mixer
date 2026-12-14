# SPDX-License-Identifier: MIT
"""Review a completed MAP independently from PAR and TRCE. No device programming."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path


def value(report, marker):
    m = re.search(marker + r":\s*([\d,]+)", report)
    if not m:
        raise ValueError(marker)
    return int(m[1].replace(",", ""))


def run(folder, manifest, root):
    sources = {}
    for row in manifest.read_text().splitlines():
        digest, p = row.split()
        if hashlib.sha256((root / p).read_bytes()).hexdigest() != digest:
            raise ValueError(p)
        sources[p] = digest
    if set(sources) != {
        *(
            s
            for s in (root / "simulation/system.f").read_text().splitlines()
            if s.startswith("rtl/")
        ),
        "constraints/ise/system.ucf",
        "scripts/ise.sh",
    }:
        raise ValueError("missing inputs")
    report = (folder / "mapped.mrp").read_text(errors="replace")
    if (
        "Mapping completed." not in (folder / "map.log").read_text(errors="replace")
        or "Design 'betty_system'" not in report
        or "xc7a200t-2-fbg484" not in report
        or value(report, "Number of errors")
    ):
        raise ValueError("Incomplete map")
    resources = {}
    for field in (
        "Slice Registers",
        "Slice LUTs",
        "occupied Slices",
        "DSP48E1s",
        "RAMB36E1/FIFO36E1s",
        "RAMB18E1/FIFO18E1s",
        "bonded IOBs",
        "BUFG/BUFGCTRLs",
        "MMCME2_ADVs",
        "PLLE2_ADVs",
        "ILOGICE2/ILOGICE3/ISERDESE2s",
        "OLOGICE2/OLOGICE3/OSERDESE2s",
        "used as Memory",
    ):
        m = re.search(
            "Number (?:of )?" + field + r":\s*([\d,]+) out of\s*([\d,]+)", report
        )
        if not m:
            raise ValueError(field)
        used, total = (int(x.replace(",", "")) for x in m.groups())
        resources[field] = {
            "used": used,
            "capacity": total,
            "percent": round(used * 100 / total, 3),
        }
    misc = {
        k: value(report, "Number " + k)
        for k in (
            "used as Flip Flops",
            "used as Latches",
            "used as Dual Port RAM",
            "used as Single Port RAM",
            "used as Shift Register",
            "used exclusively as route-thrus",
            "of unique control sets",
            "of fully used LUT-FF pairs",
            "used as OSERDESE2s",
        )
    }
    misc["RAMB36_equivalent"] = (
        resources["RAMB36E1/FIFO36E1s"]["used"]
        + 0.5 * resources["RAMB18E1/FIFO18E1s"]["used"]
    )
    warnings = {}
    for f in ("design.syr", "design.bld", "mapped.mrp"):
        txt = (folder / f).read_text(errors="replace")
        warnings[f] = dict(
            Counter(
                k
                for k in re.findall(r"WARNING:(\w+:\d+)", txt)
                if not k.startswith("Security:")
            )
        )
    return {
        "scope": "ISE 14.7 xc7a200t-2-fbg484 completed MAP. No timing, routing, pin assignment or hardware assertion. Excludes license messages.",
        "inputs": sources,
        "report_sha256": hashlib.sha256(
            (folder / "mapped.mrp").read_bytes()
        ).hexdigest(),
        "resources": resources,
        "details": misc,
        "warnings": warnings,
    }


if __name__ == "__main__":
    directory, source_list, base, output = map(Path, sys.argv[1:])
    results = run(directory, source_list, base)
    output.write_text(
        json.dumps(results, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(results["resources"]["occupied Slices"], results["resources"]["Slice LUTs"])
