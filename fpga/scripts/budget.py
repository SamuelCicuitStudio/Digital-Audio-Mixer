# SPDX-License-Identifier: MIT
"""Compute illustrative lower bounds. No RTL performance or cable assumptions."""

import csv
from fractions import Fraction
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPACITY = {
    "lut": 134600,
    "ff": 269200,
    "dsp48": 740,
    "ramb36": 365,
    "cmt": 10,
    "io": 285,
}
# Stress case: six biquads on 192 sources and a dense 192 x 32 send matrix.
STREAMS, SECTIONS, BUSES = 192, 6, 32
PRODUCTS = STREAMS * (SECTIONS * 5 + BUSES)
# Provisional reserve for I/O, pipeline fill, control, arbitration and CDC.
RESERVE = Fraction(1, 5)


def calculate(clock, fs):
    period = Fraction(clock, fs)
    shortest = int(period)
    usable = int(shortest * (1 - RESERVE))
    # Two processing frames plus two serial frames. ADC, DAC and analog in us.
    local = 75 + 75 + 20 + 4e6 / fs
    return {
        "fs_hz": fs,
        "core_hz": clock,
        "short_cycles": shortest,
        "long_cycles": ceil(period),
        "pattern_frames": period.denominator,
        "usable_cycles": usable,
        "products": PRODUCTS,
        "ideal_lanes": ceil(PRODUCTS / usable),
        "local_us": round(local, 3),
        "local_margin_us": round(250 - local, 3),
        "five_hop_allowance_us": round((300 - local) / 5, 3),
        "payload_192_mbps": round(STREAMS * fs * 32 / 1e6, 3),
        "delay_12x100ms_bytes": 12 * fs * 4 // 10,
    }


def rows():
    return [
        calculate(freq * 1_000_000, fs * 1000)
        for fs in (48, 96, 192)
        for freq in (100, 125, 150)
    ]


if __name__ == "__main__":
    data = rows()
    output = ROOT / "build" / "budget.csv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", encoding="ascii", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    print("Approximate 70% ceilings", {key: n * 7 // 10 for key, n in CAPACITY.items()})
    print(output.read_text())
