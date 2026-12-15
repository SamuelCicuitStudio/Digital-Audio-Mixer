# SPDX-License-Identifier: MIT
"""Quantify playback packets handed between NETWORK service intervals."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from ethernet import ethernet, management
from pc_peer import RATES, pattern


def vectors():
    audio = b"".join(
        ethernet(pattern(2, tag, rate, 72)) for rate in RATES for tag in [3, 4]
    )
    return {"audio.hex": audio.hex(" ") + "\n", "arp.hex": management().hex(" ") + "\n"}


BASE = "06087d49f23e81b50af06e9ade1f926a68b6a16cba7b24b4fa02664507322a10"
BENCH = "audit/network_grant.v"
ENGINES = {"vl": "Verilator", "iv": "Icarus"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hashes(earlier):
    import subprocess

    sources = [
        s
        for s in Path("simulation/duplex.f").read_text().splitlines()
        if s.startswith("rtl/")
    ]
    return {
        name: digest(
            subprocess.check_output(["git", "show", f"{BASE}:fpga/{name}"])
            if earlier and name != BENCH
            else Path(name).read_bytes()
        )
        for name in sources + [BENCH]
    }


def check(log, earlier):
    if log.count("PASS network_grant cases=2229\n") != 1 or any(
        s in log for s in ("FAIL", "ERROR", "FATAL")
    ):
        raise ValueError("incomplete or failed grant test")
    rows = [s for s in log.splitlines() if s.startswith("RX ")]
    if len(rows) != 4458:
        raise ValueError("wrong receive count")
    index = 0
    leaked = clean = flushed = 0
    for r in range(len(RATES)):
        for mode in range(3):
            for cut in range(1 if mode == 0 else 371):
                # Hand-off is at 369. One cycle later the old word was
                # already queued. The following reset must still flush it.
                good = mode == 0 or (earlier and cut < 369)
                stamp = 84 if earlier or mode == 0 or (mode == 1 and cut == 370) else 0
                lost = int(not good)
                leaked += int(mode != 0 and good)
                clean += int(mode == 0 and good)
                flushed += int(mode == 1 and cut == 370 and not good)
                expected = [
                    f"RX {r} {mode} {cut} 3 {int(good)} {int(good)} {lost} 0 {stamp}",
                    f"RX {r} {mode} {cut} 4 1 1 {lost} 0 735",
                ]
                if rows[index : index + 2] != expected:
                    raise ValueError((index, rows[index : index + 2], expected))
                index += 2
    return {
        "uninterrupted_first_played": clean,
        "interrupted_first_played": leaked,
        "interrupted_first_silent": 2226 - leaked,
        "post_write_flushes": flushed,
        "clean_followups": index // 2,
        "management_preserved": index // 2,
        "trace_sha256": digest("\n".join(rows).encode()),
    }


def review(folder, earlier, engines):
    sources = file_hashes(earlier)
    manifest = [s.split() for s in (folder / "sources").read_text().splitlines()]
    if len(manifest) != len(sources) or {p: h for h, p in manifest} != sources:
        raise ValueError("source mismatch")
    for name, contents in vectors().items():
        if (folder / name).read_bytes() != contents.encode():
            raise ValueError("vector mismatch")
    checks = []
    versions = {}
    for engine in engines:
        version = (folder / (engine + ".version")).read_text().splitlines()[0]
        if ENGINES[engine] not in version:
            raise ValueError("unexpected engine")
        versions[engine] = version
        log = (folder / (engine + ".log")).read_text()
        checks.append(check(log, earlier))
    if any(result != checks[0] for result in checks):
        raise ValueError("engine mismatch")
    edits = {
        "missing": log.replace("RX 0 0 0 3", "XX 0 0 0 3", 1),
        "interrupted": log.replace(
            f"RX 0 1 1 3 {int(earlier)} ", f"RX 0 1 1 3 {int(not earlier)} ", 1
        ),
        "wrong tag": log.replace("RX 0 1 1 4", "RX 0 1 1 3", 1),
        "timestamp": log.replace(" 735\n", " 736\n", 1),
        "queue": log.replace("3 1 1 0 0 84", "3 1 0 0 0 84", 1),
        "no pass": log.replace("PASS", "xxxx", 1),
    }
    for name, broken in edits.items():
        try:
            check(broken, earlier)
        except ValueError:
            continue
        raise ValueError(name)
    return {
        "sources": sources,
        "engines": versions,
        **checks[0],
        "rejected_mutations": list(edits),
    }


def run(old, new, engines):
    return {
        "scope": "betty_network PCM72 with AW=8. Simulated RX bytes and service permission. No PHY, PC or physical timing.",
        "baseline_commit": BASE,
        "stimulus": {
            "rate_codes_hz": RATES,
            "cut_positions": [0, 370],
            "queue_write_edge": 369,
            "cases_per_rate": 743,
            "modes": ["continuous", "single disabled edge", "disabled through cut"],
            "tick_spacing_clocks_for_all_codes": 651,
            "vectors": {k: digest(v.encode()) for k, v in vectors().items()},
        },
        "W": review(old, True, engines),
        "X": review(new, False, engines),
        "verification_files": {
            f: digest(Path(f).read_bytes())
            for f in (
                "audit/network_grant.py",
                "audit/network_grant.sh",
                "reference_models/ethernet.py",
                "reference_models/pc_peer.py",
                "simulation/duplex.f",
            )
        },
    }


if __name__ == "__main__":
    if len(sys.argv) == 2:
        for name, body in vectors().items():
            (Path(sys.argv[1]) / name).write_bytes(body.encode())
    else:
        if sys.argv[4:] not in ([], ["--verilator-only"]):
            raise ValueError("unexpected simulator option")
        engines = ("vl",) if sys.argv[4:] else ENGINES
        report = run(Path(sys.argv[1]), Path(sys.argv[2]), engines)
        Path(sys.argv[3]).write_bytes((json.dumps(report, indent=2) + "\n").encode())
        print(
            "PASS network grant",
            report["W"]["interrupted_first_played"],
            "->",
            report["X"]["interrupted_first_played"],
            "over 2226 interruptions",
        )
