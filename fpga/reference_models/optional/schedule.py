# SPDX-License-Identifier: MIT
"""A conservative reservation model, separate from the real-time mono engine."""

import math
from collections import Counter

# Do not count a spare DSP as a complete datapath. These floor costs exclude
# control, table logic, rounding, RAM adapters, floorplanning and clock overhead.
PRODUCT_DSPS = 4
WORD_DEPTH = 1024
RESERVE_PERCENT = 20
PACKS = {
    "live_fx": ["delay", "echo", "reverb", "chorus", "flanger", "phaser"],
    "stereo_speaker": ["crossover", "fir_correction", "delay"] * 2,
    "four_mic_panel": [
        "automix",
        "feedback_suppression",
        "denoise",
        "speech_enhancement",
    ],
    "conference": ["acoustic_cancellation", "denoise", "automix"],
    "metering": ["fft", "spectrum_display", "audio_analyzer"],
    "twelve_filters": ["fir_correction"] * 12,
    "twelve_echo_cancellers": ["acoustic_cancellation"] * 12,
}


def reservation(item):
    # Split block work over the next hop with a second bank. An address
    # generator would need to preserve data dependencies across these slices.
    hop = item["hop_samples"]
    buffered = 2 if hop > 1 else 1
    words = buffered * item["state_words"]
    work = item["real_products_per_job"] + item["extra_control_slots_per_job"]
    access = (item["read_write_words_per_job"] + 1) // 2
    return {
        "clock_slots_per_sample": math.ceil((work + access + 16) / hop),
        "ramb36_equivalents": math.ceil(words / WORD_DEPTH),
        "extra_latency_samples": hop,
        "model_total_ms": round(
            (item["latency_samples"] + hop) * 1000 / item["rate_hz"], 6
        ),
    }


def evaluate(rows, profile, resources):
    rate = rows[0]["rate_hz"]
    if any(x["rate_hz"] != rate for x in rows):
        raise ValueError("Mixed sample rates")
    names = {r["name"]: r for r in rows}
    if len(names) != 19 or len(rows) != 19:
        raise ValueError("Incomplete study")
    # One concurrent arithmetic server per box. It has to fit beside the
    # main engine. No critical-path timing margin is reused as compute time.
    available = profile["short_interval"] * (100 - RESERVE_PERCENT) // 100
    bram = resources["RAMB36 equivalent"]["remaining_to_70_percent"]
    dsp = resources["DSP48E1s"]["remaining_to_70_percent"]
    for row in rows:
        row["model"] = reservation(row)
        req = row["model"]
        req["max_instances_one_server_estimate"] = (
            max(
                0,
                min(
                    available // req["clock_slots_per_sample"],
                    int(bram // req["ramb36_equivalents"]),
                ),
            )
            if dsp >= PRODUCT_DSPS
            else 0
        )
    sets = {name: [name] for name in names}
    sets.update(PACKS)
    sets["all_once"] = list(names)
    results = {}
    for pack, labels in sets.items():
        required = [names[k] for k in labels]
        cost = sum(r["model"]["clock_slots_per_sample"] for r in required)
        ram = sum(r["model"]["ramb36_equivalents"] for r in required)
        lanes = math.ceil(cost / available)
        minimum_dsps = lanes * PRODUCT_DSPS
        reasons = []
        if lanes > 1:
            reasons.append("single_server_overload")
        if ram > bram:
            reasons.append("memory_reserve")
        if minimum_dsps > dsp:
            reasons.append("dsp_reserve")
        results[pack] = {
            "instances": dict(Counter(labels)),
            "slots": cost,
            "slots_remaining": available - cost,
            "min_parallel_servers": lanes,
            "min_dsp48": minimum_dsps,
            "ramb36": ram,
            "model_fits": not reasons,
            "refusals": reasons,
            "qualified_for_hardware": False,
        }
    return {
        "slots_available": available,
        "ramb36_available": bram,
        "dsp48_available": dsp,
        "core_lut_margin_to_guideline": resources["Slice LUTs"][
            "remaining_to_70_percent"
        ],
        "groups": results,
    }
