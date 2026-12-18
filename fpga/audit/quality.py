# SPDX-License-Identifier: MIT
"""Cross-check source-level inventory and the elaborated audit hierarchy."""

import ast
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


def inspect(folder):
    data = json.loads(Path("reports/audit/structure-AE.json").read_text())
    paths = sorted(Path("rtl").rglob("*.v"))
    if {p.as_posix() for p in paths} != set(data["source_by_module"].values()):
        raise ValueError("module inventory")
    lines = []
    for path in paths:
        content = path.read_text()
        if "SPDX-License-Identifier: CERN-OHL-P-2.0" not in content.splitlines()[0]:
            raise ValueError(path)
        lines.append(re.sub(r"//[^\n]*|/\*.*?\*/", "", content, flags=re.DOTALL))
    text = "\n".join(lines)
    primitive = re.findall(
        r"\b(?:DSP48\w*|RAMB\w+|MMCME\w*|PLLE\w*|[IO]BUF\w*|BUFG\w*|FIFO[0-9]\w*|[IO]SERDES\w*|[IO]DDR\w*|STARTUPE\w*|BSCANE\w*|GTE\w*)\b",
        text,
    )
    init = re.findall(r"\binitial\b|\$readmem[hb]", text)
    rtl_sha = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if (
        rtl_sha
        != json.loads(Path("reports/audit/portability-AE.json").read_text())["sha256"]
    ):
        raise ValueError("new HDL requires regeneration")
    if any(
        hashlib.sha256(Path(p).read_bytes()).hexdigest() != h
        for p, h in data["files"].items()
    ):
        raise ValueError("structural evidence is for different RTL")
    net = json.loads((folder / "hier.json").read_bytes())["modules"]
    cells = Counter(c["type"] for m in net.values() for c in m["cells"].values())
    unexpected = [c for c in cells if not c.startswith("$") and c not in net]
    latches = [c for c in cells if "latch" in c.lower()]
    if unexpected or latches or primitive or init:
        raise ValueError((unexpected, latches, primitive, init))
    warnings = []
    for line in (folder / "lint.log").read_text().splitlines():
        m = re.match(r"%Warning-([A-Z0-9_]+): ([^:]+):(\d+):(\d+): (.*)", line)
        if m:
            code, path, row, col, reason = m.groups()
            if path.startswith("build/"):
                path = next(p.as_posix() for p in paths if p.name == Path(path).name)
            warnings.append([code, path, int(row), int(col), reason])
    if Counter(w[0] for w in warnings) != data["lint_warnings"]:
        raise ValueError("lint set")
    tracked = [
        Path(s)
        for s in subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    ]
    deps = set()
    for p in tracked:
        if p.suffix == ".py":
            for node in ast.walk(ast.parse(p.read_text(encoding="utf-8-sig"))):
                if isinstance(node, ast.Import):
                    deps.update(n.name.split(".")[0] for n in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    deps.add(node.module.split(".")[0])
    external = sorted(
        deps
        - set(sys.stdlib_module_names)
        - {p.stem for p in tracked if p.suffix == ".py"}
        - {p.parent.name for p in tracked if p.suffix == ".py"}
    )
    vendor = [
        p.as_posix()
        for p in tracked
        if p.suffix.lower()
        in (
            ".xci",
            ".xco",
            ".ngc",
            ".edf",
            ".edif",
            ".dcp",
            ".ngd",
            ".ncd",
            ".bit",
            ".bin",
            ".mcs",
        )
    ]
    return {
        "scope": "Lexical scan of all rtl/*.v recursively and Yosys hierarchy after proc/opt. Lint uses disposable mailbox renames. Python imports by AST in tracked fpga scripts, excluding local names. Excludes dynamic loading, indirect dependencies, provenance and patent analysis.",
        "rtl_files": len(paths),
        "rtl_modules": len(data["source_by_module"]),
        "spdx_CERN_OHL_P_2_0": len(paths),
        "explicit_vendor_hits": primitive,
        "initial_or_readmem": init,
        "attributes": dict(Counter(re.findall(r"\(\* (.*?) \*\)", text))),
        "case_statements": len(re.findall(r"\bcase\s*\(", text)),
        "always_events": dict(
            sorted(
                Counter(
                    re.findall(
                        r"\balways\s+@([^\n]*?)(?:\s+begin|(?<=\))|$)",
                        text,
                        re.MULTILINE,
                    )
                ).items()
            )
        ),
        "elaborated_specializations": len(net),
        "unresolved_cell_types": unexpected,
        "latch_types": latches,
        "python_external_imports": external,
        "tracked_vendor_or_release_extensions": vendor,
        "warnings": warnings,
    }


if __name__ == "__main__":
    stats = inspect(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(stats["python_external_imports"], len(stats["warnings"]))
