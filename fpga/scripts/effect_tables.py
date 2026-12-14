# SPDX-License-Identifier: MIT
"""Regenerate the bounded numerical tables inside the Phase 8 report."""

import argparse
import json
from pathlib import Path

NAMES = {
    "delay": "Delay",
    "echo": "Echo",
    "reverb": "Reverb",
    "chorus": "Chorus",
    "flanger": "Flanger",
    "phaser": "Phaser",
    "crossover": "Crossover",
    "multiband": "Multiband",
    "fir_correction": "FIR",
    "feedback_suppression": "Notch controller",
    "automix": "Four-mic mix",
    "acoustic_cancellation": "AEC",
    "denoise": "Denoise",
    "speech_enhancement": "Speech",
    "fft": "FFT",
    "spectrum_display": "Display",
    "audio_analyzer": "Analyzer",
    "stereo_width": "Bus width",
    "calibration_source": "Test source",
}
GROUPS = {
    "live_fx": "Six time and modulation effects",
    "stereo_speaker": "Two crossover, FIR and delay sets",
    "four_mic_panel": "Four-mic mix, notch, denoise and speech",
    "conference": "AEC, denoise and four-mic mix",
    "metering": "FFT, display and analyzer",
    "twelve_filters": "12 FIRs",
    "twelve_echo_cancellers": "12 AECs",
    "all_once": "All studies concurrently",
}
BEGIN = "<!-- measured-table-start -->"
END = "<!-- measured-table-end -->"


def table(data):
    rates = [data["rates"][str(fs)] for fs in (48000, 96000, 192000)]
    items = [{item["name"]: item for item in entry["trials"]} for entry in rates]
    if any(s.keys() != NAMES.keys() for s in items) or data["hardware_qualified"]:
        raise ValueError("unexpected set or qualification")
    lines = [
        "| Algorithm | Products/job at 96 kHz | Hop | State KiB | Traffic MB/s | Metric ms | Slots at 48 / 96 / 192 | RAM blocks | Copies |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, title in NAMES.items():
        row = items[1][name]
        models = [item[name]["model"] for item in items]
        stats = [
            " / ".join(str(m[key]) for m in models)
            for key in [
                "clock_slots_per_sample",
                "ramb36_equivalents",
                "max_instances_one_server_estimate",
            ]
        ]
        lines.append(
            f"| {title} | {row['real_products_per_job']:,} | {row['hop_samples']} | {row['state_words'] / 256:.3f} | {row['history_bytes_per_second'] / 1e6:.3f} | {row['latency_ms']:.3f} | {' | '.join(stats)} |"
        )
    lines += [
        "",
        "### Candidate combinations",
        "",
        "Each entry gives modeled slots per sample and the result of the single-engine and memory checks. The physical admission result is **closed for every row**.",
        "",
        "| Instances on one unit | 48 kHz | 96 kHz | 192 kHz |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, title in GROUPS.items():
        cols = []
        for rate in rates:
            entry = rate["admission"]["groups"][name]
            if entry["qualified_for_hardware"]:
                raise ValueError("unexpected hardware claim")
            state = "fits" if entry["model_fits"] else "reject"
            cols.append(f"{entry['slots']:,} {state}")
        lines.append(f"| {title} | {' | '.join(cols)} |")
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path)
    cli.add_argument("document", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    content = args.document.read_text(encoding="utf8")
    if content.count(BEGIN) != 1 or content.count(END) != 1:
        raise ValueError("table boundary")
    rows = table(json.loads(args.data.read_bytes()))
    result = (
        content.split(BEGIN)[0]
        + BEGIN
        + "\n\n"
        + rows
        + "\n\n"
        + END
        + content.split(END)[1]
    )
    if args.check:
        if result != content:
            raise ValueError("stale table")
    else:
        args.document.write_text(result, encoding="utf8", newline="\n")
