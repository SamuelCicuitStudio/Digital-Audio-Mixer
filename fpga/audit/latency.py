# SPDX-License-Identifier: MIT
"""Validate timing and isolation signatures. Keep converter and host latency unknown."""

import hashlib
import json
import re
import sys
from pathlib import Path

RATES = (48000, 96000, 192000)


def read(folder, log, stimuli):
    checks = {}
    for line in (folder / "sources").read_text().splitlines():
        digest, f = line.split()
        if hashlib.sha256(Path(f).read_bytes()).hexdigest() != digest:
            raise ValueError(f)
        checks[f] = digest
    for f in stimuli:
        checks[f] = hashlib.sha256((folder / f).read_bytes()).hexdigest()
    lines = (folder / log).read_text().splitlines()
    if any("FAIL" in s or "ERROR" in s for s in lines):
        raise ValueError("simulation error")
    return {
        "sha256": checks,
        "traces": [s for s in lines if s.startswith(("PASS ", "IMPULSE ", "LANES "))],
        "simulator": (folder / "version").read_text().splitlines()[0],
    }


def collect(lanes, impulse):
    parallel = read(lanes, "lanes.log", ["samples.hex", "lanes.hex"])
    isolated = read(impulse, "run.log", ["system.cfg"])
    expected = [
        f"LANES rate={fs} scenes=13 rows=14 terms=86 completed=432" for fs in RATES
    ]
    if parallel["traces"] != [
        *expected,
        "PASS lanes checks=25344 silent=6336 profiles=36",
    ]:
        raise ValueError("incomplete lane tests")
    if len(isolated["traces"]) != 7 or isolated["traces"][-1] != "PASS impulse cases=6":
        raise ValueError("incomplete impulse tests")
    rates = {}
    for i, fs in enumerate(RATES):
        observations = []
        for bypass in (0, 1):
            row = isolated["traces"][2 * i + bypass]
            m = re.fullmatch(
                r"IMPULSE rate=(\d+) bypass=(\d+) received=(\d+) complete=(\d+) raw=(\d+) wet=(\d+) aux=(\d+) record=(\d+) play=(\d+)",
                row,
            )
            if not m:
                raise ValueError(row)
            rate, mode, tick, end, raw, wet, aux, record, play = map(int, m.groups())
            if (rate, mode, tick) != (fs, bypass, 37) or (
                raw - 128,
                wet - 160,
                aux - 192,
                play - 224,
            ) != (record,) * 4:
                raise ValueError(row)
            observations.append([end, raw, wet, aux, record, play])
        if observations[0] != observations[1]:
            raise ValueError("bypass mismatch")

        def delay(bits, fs=fs):
            return round(bits * 1e6 / (256 * fs), 5)

        rates[fs] = {
            "period_us": delay(256),
            "observed_slots_us": {
                "main_l_raw": delay(raw),
                "main_r_wet": delay(wet),
                "flex7_wet": delay(aux),
                "usb_capture_tdm_only": delay(record),
                "usb_play_to_flex8": delay(play),
            },
            "normalized_local_us": delay(record),
            "link_six_extra_us": delay(5 * 256),
            "estimated_remote_us": delay(record + 5 * 256),
            "remaining_local_250us": round(250 - delay(record), 5),
            "remaining_stretch_150us": round(150 - delay(record), 5),
            "remaining_remote_300us": round(300 - delay(record + 5 * 256), 5),
        }
    return {
        "scope": "Serial bit indices on synchronous ideal ports at fixed phase. Normalize by slot offset. Remote adds the separately verified 5-sample alignment. No converter, PHY, computer, filter group delay or physical measurement.",
        "parallel": parallel,
        "impulse": isolated,
        "rates": rates,
    }


if __name__ == "__main__":
    lanes, impulse, out = map(Path, sys.argv[1:])
    data = collect(lanes, impulse)
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n")
    print(data["rates"][96000])
