# SPDX-License-Identifier: MIT
"""Verify cross-references between the public review, decision gates and tracker."""

import re
from collections import Counter
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
AUDIT = DOCS / "FPGA-ENGINEERING-AUDIT.md"
GATE = DOCS / "FPGA-DEVELOPMENT-ROADMAP.md"
TRACKER = DOCS / "FPGA-CONCERNS-TRACKER.md"


def read(file):
    return file.read_text(encoding="utf8")


def check_links(file):
    # Only local document links and simple Markdown heading anchors.
    links = 0
    for name in re.findall(r"\]\(([^)]+)\)", read(file)):
        if name.startswith("https://"):
            continue
        path, _, anchor = name.partition("#")
        page = (file.parent / path).resolve() if path else file
        if not page.is_file():
            raise ValueError(f"{file.name} missing {name}")
        if anchor and page.suffix == ".md":
            headings = re.findall(r"^#+ (.+)$", read(page), re.MULTILINE)
            if anchor not in [
                re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings
            ]:
                raise ValueError(f"{file.name} heading {name}")
        links += 1
    return links


def main():
    audit = read(AUDIT)
    tracker = read(TRACKER)
    gates = read(GATE).split("## Hardware selection gate")[1]
    index = audit.split("## Review index")[1]
    for section, count in ((gates, 18), (index, 61)):
        ids = re.findall(r"^\| (\d\d) ", section, re.MULTILINE)
        if ids != [f"{i:02}" for i in range(1, count + 1)]:
            raise ValueError(f"expected ordered entries 1 to {count}")
        for row in section.splitlines():
            if re.match(r"^\| \d\d ", row) and "](" not in row:
                raise ValueError(row)
    entries = re.split(
        r"^### (B\d+)\n",
        audit.split("## Issue register")[1].split("## RTL quality")[0],
        flags=re.MULTILINE,
    )[1:]
    ids = entries[::2]
    if len(ids) != len(set(ids)) or set(ids) != {
        f"B{i:02}" for i in range(1, len(ids) + 1)
    }:
        raise ValueError("duplicate or missing finding")
    issues = dict(zip(ids, entries[1::2], strict=True))
    severity = Counter()
    status = Counter()
    levels = []
    for line in tracker.splitlines():
        if not line.startswith("| [B"):
            continue
        key, subject, label, level, evidence, action, state = (
            x.strip() for x in line.strip("|").split("|")
        )
        name = key.split("]")[0][1:]
        detail = issues.pop(name)
        if not all([subject, label, evidence, action, state]) or not re.fullmatch(
            "P[0-3]", level
        ):
            raise ValueError(line)
        if f"**{level} · " not in detail or f"\n- {state} · " not in detail:
            raise ValueError(f"status mismatch at {name}")
        if not re.search(r"^- Effort [SML] · ", detail, re.MULTILINE) or "#L" not in detail:
            raise ValueError(f"source or effort missing for {name}")
        levels.append(level)
        severity[level] += 1
        status[state] += 1
    if issues or levels != sorted(levels):
        raise ValueError(f"untracked issues or priorities out of order {list(issues)}")
    total = sum(check_links(f) for f in (AUDIT, GATE, TRACKER))
    print("61 topics, 18 gates,", len(ids), "issues,", total, "local references")
    print(dict(severity), dict(status))


if __name__ == "__main__":
    main()
