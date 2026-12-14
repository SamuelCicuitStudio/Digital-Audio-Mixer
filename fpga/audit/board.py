# SPDX-License-Identifier: MIT
"""Check conditional I/O reservations against the actual ISE package, without LOCs."""

import hashlib
import json
import math
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def group(label, pads, clocks=0, pairs=0, dqs=0):
    return {
        "label": label,
        "pads": pads,
        "clock_inputs": clocks,
        "differential_pairs": pairs,
        "strobes": dqs,
    }


def plan():
    return {
        "16": [
            group("ADC data, BCLK, FS", 4, 1),
            group("DAC data", 2),
            group("USB controller data, BCLK, FS", 6, 1),
            group("MCU SPI, mute, permit", 6),
            group("core clock, tick, lock, sync, oscillator bus", 6, 1),
            group("diagnostics", 4),
            group("expansion", 8),
        ],
        "15": [
            group("NETWORK RGMII and control", 16, 1),
            group("LINK A RGMII and control", 16, 1),
        ],
        "13": [
            group("LINK B RGMII and control", 16, 1),
            group("Linux bidirectional byte and control", 14),
        ],
        "14": [group("quad SPI data, select and PUDC_B", 6), group("debug", 8)],
        "35": [group("DDR DQ DM DQS", 22, pairs=2, dqs=2), group("VREF", 2)],
        "34": [
            group("DDR address, command, control, CK", 26, pairs=1),
            group("memory system and delay reference clocks", 4, 2, 2),
            group("VREF", 2),
        ],
    }


def check(catalog, package, inventory, volts):
    # Screen two adjacent banks as an optional unit, never count clock or
    # strobe sites again on top of the general pad total.
    if not any(
        {"34", "35"} <= set(g) and abs(g.index("35") - g.index("34")) == 1
        for g in catalog["groups"]
    ):
        raise ValueError("memory column")
    if volts["34"] != volts["35"] or volts["34"] != 1.5:
        raise ValueError("memory rail")
    if any(volts[k] != 1.8 for k in ("0", "14", "15", "16", "13")):
        raise ValueError("configuration or peripheral rail")
    result = {}
    for k, uses in inventory.items():
        caps = catalog["banks"][k]
        pads = package[k]
        if len(pads) != caps["user"]:
            raise ValueError("catalog mismatch")
        used = {
            s: sum(r[s] for r in uses)
            for s in ("pads", "clock_inputs", "differential_pairs", "strobes")
        }
        if used["pads"] > caps["user"]:
            raise ValueError("pad overflow")
        if k == "14":
            tags = ["_D00_", "_D01_", "_D02_", "_D03_", "_FCS_B_", "_PUDC_B_"]
            if not all(sum(tag in p for p in pads) == 1 for tag in tags):
                raise ValueError("configuration sites")
        free = [p for p in pads if "VREF" not in p or k not in ("34", "35")]
        if k in ("34", "35") and len(pads) - len(free) != 2:
            raise ValueError("reference count")
        # Work on functional aliases only. Reserve BOTH sides of CC pairs
        # in the packing check, even for single ended inputs.
        pairs = {
            p
            for p in free
            if re.search("P_T[0-3]", p) and p.replace("P_T", "N_T") in free
        }
        clock = {p for p in pairs if "MRCC" in p or "SRCC" in p}
        if used["clock_inputs"] > len(clock):
            raise ValueError("clock pair overflow")
        if k == "34" and sum("MRCC" in p for p in clock) < 2:
            raise ValueError("memory clocks")
        if k == "34" and used["differential_pairs"] - used["clock_inputs"] > len(
            pairs - clock
        ):
            raise ValueError("DDR clock pair")
        if k == "35":
            lanes = 0
            for i in range(4):
                lane = [p for p in free if f"_T{i}_" in p]
                if len(lane) >= 11 and any(
                    "DQS" in p for p in pairs.intersection(lane)
                ):
                    lanes += 1
            if lanes < used["strobes"]:
                raise ValueError("strobe lanes")
        guard = used["clock_inputs"] if k not in ("34", "35") else 0
        spare = len(pads) - used["pads"] - guard
        if spare < 0 or used["differential_pairs"] > len(pairs):
            raise ValueError("pair packing")
        result[k] = dict(
            vcco=volts[k],
            uses=uses,
            **used,
            available=len(pads),
            paired_clock_guards=guard,
            remaining=spare,
        )
    return result


def sample_budget(rate):
    peak = math.ceil(rate * 1.0002 / 8000)
    return {
        "tdm8_hz": rate * 256,
        "mclk_example_hz": rate * 256,
        "controller_tdm_bytes_per_second_one_way": rate * 16 * 4,
        "usb_pcm_bytes_per_second_one_way": rate * 12 * 4,
        "usb_peak_bytes": peak * 48,
        "controller_eight_peak_intervals_bytes_one_way": 8 * peak * 48,
        "network_bps_one_way": rate * 378 * 8,
        "link_payload_bps_one_way": rate * 345 * 8,
        "link_with_packet_overhead_bps_one_way": rate * 447 * 8,
        "remaining_us_local": round(250 - 3e6 / rate, 3),
        "remaining_us_remote": round(300 - 8e6 / rate, 3),
    }


def study(xml, root):
    catalog = json.loads((root / "mig-catalog.json").read_text())
    digest = hashlib.sha256(xml.read_bytes()).hexdigest()
    if digest != catalog["source_sha256"]["xc7a200tfbg484_pkg.xml"]:
        raise ValueError("different ISE part file")
    package = {
        b.get("Bank"): [p.get("IOType") for p in b]
        for b in ET.parse(xml).iter("BankInfo")
    }
    volts = {k: 1.5 if k in ("34", "35") else 1.8 for k in [*package, "0"]}
    result = check(catalog, package, plan(), volts)
    negative = []
    for expected, bank, extra, v in [
        ("pad overflow", "13", group("over", 6), {}),
        ("clock pair overflow", "16", group("extra", 2, 2), {}),
        ("configuration or peripheral rail", "14", None, {"14": 3.3}),
        ("memory rail", "35", None, {"35": 1.8}),
        ("strobe lanes", "35", group("more DQS", 6, pairs=3, dqs=3), {}),
    ]:
        attempt = plan()
        if extra:
            attempt[bank].append(extra)
        try:
            check(catalog, package, attempt, volts | v)
        except ValueError as error:
            if str(error) != expected:
                raise
            negative.append(expected)
        else:
            raise ValueError("negative accepted")
    without = sum(r["pads"] for k, r in result.items() if k not in ("34", "35"))
    total = sum(r["pads"] for r in result.values())
    bits = 77845216  # UG470 table 1-1, XC7A200T, uncompressed
    return {
        "scope": "Conditional board budget. No pin assignment, memory generator, adapter RTL, board timing or hardware qualification.",
        "part": "XC7A200T-2FBG484I",
        "catalog_package_sha256": digest,
        "banks": result,
        "pads_without_memory": without,
        "pads_with_memory": total,
        "remaining_after_clock_pair_guards": sum(
            r["remaining"] for r in result.values()
        ),
        "intentional_rejections": negative,
        "rates": {f: sample_budget(f) for f in (48000, 96000, 192000)},
        "configuration": {
            "uncompressed_bits": bits,
            "bytes_per_image": bits // 8,
            "two_images_bytes": bits // 4,
            "example_x4_at_25MHz_seconds": bits / 1e8,
            "generated": False,
        },
        "jitter_only_120dB_at_20kHz_ps": round(1e-6 / (2 * math.pi * 20000) * 1e12, 3),
    }


if __name__ == "__main__":
    report = study(Path(sys.argv[1]), Path("reports/audit"))
    Path(sys.argv[2]).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        report["pads_without_memory"],
        report["pads_with_memory"],
        report["remaining_after_clock_pair_guards"],
    )
