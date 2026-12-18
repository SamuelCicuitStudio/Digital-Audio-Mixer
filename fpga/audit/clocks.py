# SPDX-License-Identifier: MIT
"""Check the declared synchronizers in Yosys's hierarchy and qualify the frequency experiment."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def hierarchy(source):
    modules = json.loads(source.read_bytes())["modules"]
    counts = Counter()

    def visit(name):
        mod = modules[name]
        kind = mod["attributes"].get("hdlname", name).lstrip(chr(92))
        nets = mod["netnames"]
        cells = list(mod["cells"].values())

        def bits(n):
            return nets[n]["bits"]

        def sync(n):
            attr = nets[n]["attributes"]
            require(
                attr.get("ASYNC_REG") == "TRUE" and attr.get("SHREG_EXTRACT") == "NO", n
            )

        def ff(q):
            drivers = [c for c in cells if c["connections"].get("Q") == bits(q)]
            require(len(drivers) == 1 and drivers[0]["type"] in ("$sdff", "$adff"), q)
            return drivers[0]["connections"]

        def only_d(ids):
            loads = Counter(
                b
                for c in cells
                for p, values in c["connections"].items()
                if c["port_directions"][p] == "input"
                for b in values
                if b in ids
            )
            require(loads == Counter(ids), loads)

        def pair(src, one, two, clk, rst):
            sync(one)
            sync(two)
            a, b = ff(one), ff(two)
            require(a["D"] == bits(src) and b["D"] == bits(one), one)
            only_d(bits(one))
            for c in (a, b):
                require(
                    c["CLK"] == bits(clk) and c.get("ARST", c.get("SRST")) == bits(rst),
                    one,
                )
            counts[src] += len(bits(one))

        if kind == "frame_fifo":
            require(bits("clear") == bits("rrst") + bits("wrst"), "FIFO reset order")
            pair("wgray", "w1", "w2", "rclk", "rrst")
            pair("rgray", "r1", "r2", "wclk", "wrst")
            counts["fifo"] += 1
        if kind == "reset_release":
            sync("chain")
            c = ff("chain")
            q = bits("chain")
            require(
                c["D"] == ["0", q[0]]
                and [q[1]] == bits("reset")
                and c["CLK"] == bits("clk")
                and c["ARST"] == bits("clear"),
                kind,
            )
            only_d([q[0]])
            counts["releases"] += 1
        if kind == "audio_bridge":
            pair("events", "e1", "e2", "clk", "creset")
            pair("change", "toggle1", "toggle2", "clk", "rst")
            for child, w, r in [("to_core", "bclk", "clk"), ("to_peer", "clk", "bclk")]:
                q = mod["cells"][child]["connections"]
                require(
                    q["wclk"] == bits(w)
                    and q["rclk"] == bits(r)
                    and q["clear"] == [bits("breset" if c == "bclk" else "creset")[0]
                                       for c in (r, w)],
                    child,
                )
            counts["bridges"] += 1
        if kind == "betty_system":
            for child, c in [("converters", "adc_clk"), ("controller", "usb_clk")]:
                q = mod["cells"][child]["connections"]
                require(q["clk"] == bits("clk") and q["bclk"] == bits(c), child)
        for cell in cells:
            if cell["type"] in modules:
                visit(cell["type"])

    visit("betty_system")
    require(
        counts
        == {
            "bridges": 2,
            "fifo": 4,
            "releases": 6,
            "change": 6,
            "wgray": 16,
            "rgray": 16,
            "events": 6,
        },
        counts,
    )
    return dict(sorted(counts.items()))


def trials(root):
    def trace(n):
        return [
            x
            for x in (root / n).read_text().splitlines()
            if x.startswith(("DRIFT", "PASS", "FAIL"))
        ]

    log = trace("vl.log")
    require(
        log == trace("iv.log") and len(log) == 73 and log[-1].startswith("PASS drift"),
        "mismatch",
    )
    rows = []
    modes = ["sample_feedback", "feedback_64", "external_prelock_64"]
    for mode in range(3):
        for fs in [48000, 96000, 192000]:
            for ppm in [-10, -50, -100, -200, 10, 50, 100, 200]:
                label, m, f, p, loss, peak, delta, unbounded = log[len(rows)].split()
                require(
                    (label, int(m), int(f), int(p)) == ("DRIFT", mode, fs, ppm),
                    "scenario",
                )
                if mode == 2:
                    require(
                        loss == "-1" and delta == "0" and int(peak) <= 2,
                        "external lock",
                    )
                rows.append(
                    [
                        modes[mode],
                        fs,
                        ppm,
                        int(loss),
                        int(peak),
                        int(delta),
                        int(unbounded),
                    ]
                )
    held = {mode: sum(r[0] == mode and r[3] < 0 for r in rows) for mode in modes}
    require(
        log[-1] == f"PASS drift tests=72 held={sum(held.values())} ticks=65536",
        "summary",
    )
    return {
        "simulators": ["Icarus", "Verilator"],
        "samples_per_case": 65536,
        "held_of_24": held,
        "columns": [
            "model",
            "rate_hz",
            "ppm",
            "first_unlock_or_minus_one",
            "peak_ticks_before_loss",
            "rounded_final_sample_offset",
            "uncompensated_tick_drift_truncated",
        ],
        "rows": rows,
    }


if __name__ == "__main__":
    structures, runs, out = map(Path, sys.argv[1:])
    paths = [
        *map(Path, (structures / "files.f").read_text().splitlines()),
        Path("audit/drift.v"),
    ]
    result = {
        "scope": "Pre-map checks on named synchronizers. No MTBF, skew, metastability or physical clock certification. Trim scale 1 ppm/code is an experiment. Third model uses an ideal external reference.",
        "sha256": {
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths
        },
        "synchronizers": hierarchy(structures / "hier.json"),
        "experiments": trials(runs),
    }
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n")
    print(result["synchronizers"], result["experiments"]["held_of_24"])
