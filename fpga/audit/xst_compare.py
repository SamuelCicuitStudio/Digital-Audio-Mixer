# SPDX-License-Identifier: MIT
"""Archive XST warning and memory composition, with no local paths or netlists."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path


def summarize(folder, evidence):
    data = json.loads(evidence.read_text())
    raw = (folder / "design.syr").read_bytes()
    text = raw.decode("ascii", errors="replace")
    counts = Counter(re.findall(r"^\s*WARNING:(\S+)", text, flags=re.MULTILINE))
    if (
        counts != data["categories"]
        or sum(counts.values()) != data["warnings"]
        or not re.search(r"Number of errors\s*:\s*0\b", text)
    ):
        raise ValueError("wrong XST report")
    memory = re.findall(
        r"^\s*(\d+x\d+-bit [^\n:]+? (?:block|distributed) RAM)\s+: (\d+)",
        text,
        flags=re.MULTILINE,
    )
    if not memory:
        raise ValueError("missing memory")
    trimmed = Counter(
        re.sub(r"\d+", "#", s) for s in re.findall(r"Xst:2677 - Node <([^>]+)>", text)
    )
    if sum(trimmed.values()) != counts["Xst:2677"]:
        raise ValueError("unclassified sequential nodes")
    cells = {
        t: int(n)
        for t, n in re.findall(
            r"^#\s+(RAMB36E1|RAMB18E1|DSP48E1)\s+:\s+(\d+)", text, flags=re.MULTILINE
        )
    }
    if cells["DSP48E1"] != data["estimated_utilization"]["Number of DSP48E1s"]:
        raise ValueError("multiplier count")
    return {
        "syr_sha256": hashlib.sha256(raw).hexdigest(),
        "evidence": evidence.name,
        "memory": {k: int(v) for k, v in memory},
        "primitives": cells,
        "unconnected_sequential": dict(trimmed.most_common()),
        "warning_categories": dict(counts),
        "estimated": data["estimated_utilization"],
    }


if __name__ == "__main__":
    base, changed, dest = map(Path, sys.argv[1:])
    a = summarize(base, Path("reports/implementation/S027D-xst.json"))
    b = summarize(changed, Path("reports/audit/synthesis-T.json"))
    measurements = {
        "scope": "XST before optimization by MAP. The T implementation also includes functional changes since the baseline.",
        "baseline": a,
        "T": b,
        "estimated_difference": {
            k: v - a["estimated"][k] for k, v in b["estimated"].items()
        },
    }
    dest.write_text(
        json.dumps(measurements, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(measurements["estimated_difference"])
