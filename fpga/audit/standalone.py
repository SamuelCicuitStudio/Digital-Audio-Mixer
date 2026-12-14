# SPDX-License-Identifier: MIT
"""Compare BP1 capture positions from simulated systems and offline loop checks."""

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
import control
from ethernet import ethernet
from membership import Member, admit
from pc_peer import Packet

RATES = (48000, 96000, 192000)
OLD = "a96e2d9e98f738983b5acef699150aebcec67dc86fbad31180f52c1f99e56cf3"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prior(path):
    if digest(path) != OLD:
        raise ValueError("need control.py from dff75cf with LF line endings")
    spec = importlib.util.spec_from_file_location("admission_before_B29", path)
    previous = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = previous
    spec.loader.exec_module(previous)
    return previous


def check_packets(root, block):
    folder = root / str(block)
    log = (folder / "run.log").read_text()
    frames = (folder / "capture.hex").read_text().splitlines()
    if len(frames) != 60 or log.count("PASS system frames=60 ") != 1 or "FAIL" in log:
        raise ValueError(("incomplete standalone case", block))
    for n, line in enumerate(frames):
        tick = n % 20
        raw = bytes.fromhex(line)
        # Local ADC test codes on six inputs, zero on every other slot.
        words = tuple((i + 1) * 65536 if tick and i < 6 else 0 for i in range(72))
        expected = ethernet(Packet(1, 7, tick, tick, RATES[n // 20], 72, words))
        if len(raw) != 438 or raw[:366] != expected:
            raise ValueError(("capture mismatch", block, n))
    return digest(folder / "capture.hex")


def accepted(module, block, pin, rate, *, fade, linked, usb, cable):
    def empty():
        return {row: [] for row in module.ROWS}

    port = 12 * block + pin
    m = Member(
        uid=7, slot=block, a=(), b=(), epoch=1, generation=1, inputs=1 << pin, rate=rate
    )
    masks = admit([m], assigned={7: block}, epoch=1, generation=1, rate=rate)["masks"]
    if linked:
        masks[(block + 1) % 6] = 0
    before = {u: empty() for u in masks}
    after = {u: empty() for u in masks}
    after[block]["Main L"] = [((24 if usb else 108) + pin, 1)]
    monitor = f"capture/{pin}" if usb else f"record/{port if linked else pin}"
    edges = [module.Wire(monitor, f"usb/{pin}" if usb else f"net/{pin}")]
    if cable:
        edges.append(module.Wire(f"out/{block}/Main L", f"adc/{port}"))
    try:
        module.compile_line(
            masks,
            block,
            after,
            extra=edges,
            rate=rate,
            previous=before if fade else None,
        )
    except ValueError as e:
        if str(e) != "feedback":
            raise
        return False
    return True


def policy(module):
    counts = {}
    for name, linked, usb in [
        ("standalone_network", False, False),
        ("line_network", True, False),
        ("standalone_usb", False, True),
    ]:
        totals = {"closed_rejected": 0, "closed_accepted": 0, "open_accepted": 0}
        for block in range(6):
            for pin in range(12):
                for rate in RATES:
                    for fade in (False, True):
                        params = {"fade": fade, "linked": linked, "usb": usb}
                        args = (module, block, pin, rate)
                        closed = accepted(*args, **params, cable=True)
                        expected = (
                            module is not control
                            and not linked
                            and not usb
                            and block != 0
                        )
                        if closed != expected or not accepted(
                            *args, **params, cable=False
                        ):
                            raise ValueError(
                                (
                                    "unexpected policy outcome",
                                    name,
                                    block,
                                    pin,
                                    rate,
                                    fade,
                                )
                            )
                        totals["closed_accepted" if closed else "closed_rejected"] += 1
                        totals["open_accepted"] += 1
        counts[name] = totals
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "baseline", "output"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    old = prior(a.baseline)
    sources = {
        p: h
        for h, p in (r.split() for r in (a.folder / "sources").read_text().splitlines())
    }
    expected = {
        "simulation/system.f",
        *Path("simulation/system.f").read_text().splitlines(),
        "audit/standalone.sh",
        *(f"build/vectors/system.{ext}" for ext in ["arp", "cfg", "dac", "net"]),
    }
    if sources.keys() != expected or any(
        digest(Path(p)) != h for p, h in sources.items()
    ):
        raise ValueError("changed HDL experiment")
    captures = [check_packets(a.folder, i) for i in range(6)]
    if len(set(captures)) != 1:
        raise ValueError("transmitted data changed with the saved logical block")
    models = ["control", "membership", "ethernet", "pc_peer", "fixed_point/fabric"]
    report = {
        "simulator": (a.folder / "iv.version").read_text().splitlines()[0],
        "scope": "Six standalone slot settings, each with six driven inputs, all 72 capture slots per packet checked. Offline tests separately try each of 12 inputs one at a time with static and transition admission, with and without a return cable. No physical cabling or controller enforcement.",
        "rates": RATES,
        "stored_blocks": list(range(6)),
        "frames_checked": len(captures) * 60,
        "capture_bytes_per_frame": 366,
        "capture_log_sha256_by_block": captures,
        "fixture_sha256": digest(a.folder / "sys.v"),
        "files": sources,
        "reader_sha256": digest(Path(__file__)),
        "models": {f: digest(Path("reference_models") / (f + ".py")) for f in models},
        "before_source_sha256": OLD,
        "before": policy(old),
        "after": policy(control),
    }
    a.output.write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(report["frames_checked"], "captures", report["after"])


if __name__ == "__main__":
    main()
