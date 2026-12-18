# SPDX-License-Identifier: MIT
"""Audit a read-only Vivado audio re-time against the frozen AE peer."""
import json
from pathlib import Path
import re
import sys

import vivado_baseline as base
from peer import require


def evaluate(folder):
    parent = json.loads((base.ROOT / "reports/audit/vivado-AE-peer.json").read_text())
    checkpoint = base.digest(folder.parent / "peer2500/route.dcp")
    require(parent["checkpoint_sha256"] == checkpoint, "parent")
    script = base.digest(folder / "audio_limits.tcl")
    require(script == base.digest(base.PROJECT / "audio_limits.tcl"), "script")
    log = (folder / "vivado.log").read_text(errors="replace")
    require("ERROR:" not in log and "CRITICAL WARNING:" not in log, "Vivado failure")
    result = dict(scope="AE peer route only. Ideal edges and assumed external budgets.",
                  checkpoint_sha256=checkpoint, script_sha256=script, rates_kHz={})
    ports = {"adc_fs", "usb_fs"} | {
        f"{p}[{i}]" for p in ("adc_in", "dac_out", "usb_in", "usb_out") for i in range(2)}
    for rate, ns in [(96, 40.690), (48, 81.380)]:
        def read(name):
            return (folder / str(rate) / name).read_text(errors="replace")

        require(f"Completed audio rate {rate}" in log, rate)
        clocks = re.findall(r"^(\w+_clk) +([\d.]+) +\{0.000 ([\d.]+)\} +P +\{(\w+)\}", read("clocks.rpt"), re.M)
        require({(c, float(t), float(h), p) for c, t, h, p in clocks} == {
            ("core_clk", 8, 4, "clk"), ("converter_clk", ns, ns/2, "adc_clk"),
            ("peer_clk", ns, ns/2, "usb_clk")}, clocks)
        timing = base.timing(read("timing.rpt"), bounded=True)
        require(not any(timing["checks"].values()), timing["checks"])
        require(all(c["failing"] == 0 for c in timing["overall"].values()), "slack")
        require(timing["between_clocks"] == parent["timing"]["between_clocks"], "changed crossings")
        skew = re.findall(r"^\s+(?:Slow|Fast)\s+4\.000\s+(\S+)\s+(\S+)\s*$", read("skew.rpt"), re.M)
        require(len(skew) == 8 and all(float(s) >= 0 for _, s in skew), skew)
        coverage = re.findall(r"^\d+ +Max Delay Datapath Only +max_dpo=7 .*? +100\.00 +100\.00 *$", read("exceptions.rpt"), re.M)
        require(len(coverage) == 4, "exception coverage")
        rows = [row.split("\t") for row in read("ports.tsv").splitlines()]
        require(len(rows) == 20 and {(p, k) for p, k, _ in rows} ==
                {(p, k) for p in ports for k in ("min", "max")}, "port coverage")
        require(all(float(s) >= 0 for _, _, s in rows), "port slack")
        result["rates_kHz"][rate] = dict(period_ns=ns, timing=timing,
            gray_skew_ns=[float(t) for t, _ in skew],
            port_slack_ns={p: {k: float(s) for n, k, s in rows if n == p} for p in sorted(ports)},
            sha256={n: base.digest(folder / str(rate) / n) for n in
                    ("timing.rpt", "clocks.rpt", "skew.rpt", "exceptions.rpt", "ports.tsv")})
    return result


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(evaluate(Path(sys.argv[1])), indent=2) + "\n")
