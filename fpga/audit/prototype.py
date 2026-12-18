# SPDX-License-Identifier: MIT
"""Validate prototype package, independent of the archived board study."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANKS = ROOT / "constraints/vivado"
CLOCKS = {"clk": "core_clk", "adc_clk": "converter_clk", "usb_clk": "peer_clk"}


def rows(name):
    with (BANKS / name).open(newline="") as src:
        return list(csv.DictReader(src))


def verify(io=None):
    contract = json.loads((ROOT / "contracts/betty-system-v0.1.json").read_bytes())
    ports = {}
    for group in contract["groups"]:
        for entry in group.get("ports", []):
            name = entry["name"]
            domain = "core_clk"
            if name in ("adc_clk", "adc_fs", "adc_in", "dac_out"):
                domain = "converter_clk"
            elif name in ("usb_clk", "usb_fs", "usb_in", "usb_out"):
                domain = "peer_clk"
            for i in range(entry["bits"]):
                bit = name if entry["bits"] == 1 else f"{name}[{i}]"
                ports[bit] = entry["direction"], domain
    assigned = rows("prototype.csv")
    candidates = rows("reservations.csv")
    all_rows = assigned + candidates
    if len(assigned) != 187 or set(ports) != {r["port"] for r in assigned}:
        raise ValueError("port coverage")
    if len(all_rows) != 285 or len({r["pin"] for r in all_rows}) != 285:
        raise ValueError("package coverage")
    fixed = (BANKS / "prototype.xdc").read_text().splitlines()
    expected = []
    for r in assigned:
        port, pin, func = r["port"], r["pin"], r["function"]
        if (r["direction"], r["clock"]) != ports[port] or r["standard"] != "LVCMOS18":
            raise ValueError(port)
        if re.search(r"VREF|PUDC|CCLK|FCS|_D0[0-3]|_RS[01]|_CSI|_DOUT", func):
            raise ValueError(func)
        if port in CLOCKS:
            mate = func.replace("P_T", "N_T")
            if not re.search(r"P_T\d_(MR|SR)CC", func) or not any(
                p["function"] == mate and p["allocation"] == "HOLD" for p in candidates
            ):
                raise ValueError(f"clock pair {port}")
        extra = " DRIVE 8 SLEW SLOW" if r["direction"] == "output" else ""
        expected.append(f"set_property -dict {{PACKAGE_PIN {pin} IOSTANDARD LVCMOS18{extra}}} [get_ports {{{port}}}]")
    if expected != [line for line in fixed if "PACKAGE_PIN" in line]:
        raise ValueError("XDC and CSV differ")
    delays = Counter()
    for line in (BANKS / "interfaces.xdc").read_text().splitlines():
        if line.startswith("#"):
            continue
        clock = re.search(r"get_clocks (\w+)", line)[1]
        sense = re.search(r" -(min|max) ", line)[1]
        direction = line.split("_")[1]
        for word in re.search(r"get_ports \{(.*)\}", line)[1].split():
            for bit in ports:
                if bit == word or word == bit.split("[")[0] + "[*]":
                    if ports[bit] != (direction, clock):
                        raise ValueError(bit)
                    delays[bit, sense] += 1
    if delays != Counter((p, s) for p in ports if p not in CLOCKS for s in ("min", "max")):
        raise ValueError("external delay coverage")
    if io:
        table = {}
        for line in io.read_text(errors="replace").splitlines():
            fields = [f.strip() for f in line.split("|")]
            if len(fields) > 13 and fields[4].startswith("IO_"):
                table[fields[1]] = fields
        for r in all_rows:
            f = table[r["pin"]]
            if (f[4], f[7]) != (r["function"], r["bank"]):
                raise ValueError(r)
            if "port" in r and (f[2], f[5], f[6], f[13]) != (
                r["port"], r["direction"].upper(), r["standard"], "FIXED"
            ):
                raise ValueError(f)
    return dict(Counter(r["bank"] for r in assigned))


if __name__ == "__main__":
    print("PASS prototype", verify(Path(sys.argv[1]) if sys.argv[1:] else None))
