# SPDX-License-Identifier: MIT
"""Deterministic resource screen. Read measured AE/S029 evidence, never launch a build."""

import csv
import json
import sys
from hashlib import sha256
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from reference_models.fixed_point.fabric import compile_graph
from audit.ae_source import FROZEN, source

REPORT = ROOT / "reports/audit/advanced-audio.json"
FIGURE = REPORT.with_suffix(".svg")
RATES = (48000, 96000, 192000)
# Acceptance to next ready, slowest allowed first strobe. See tb_burst.v.
BURSTS = {2: (28, 35, 26), 64: (59, 66, 57), 128: (91, 98, 89)}
CLOCK = 125_000_000
MIB = 1 << 20
C1_ALLOWANCE = 16  # planning space for unmeasured interfaces, not a measurement
OUTPUT_LANES = 8  # 7 Main/FLEX pairs plus independent stereo cue


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf8"))


def changed(inputs):
    mismatch = []
    for path, expected in inputs.items():
        data = (ROOT / path).read_bytes()
        if expected not in [
            sha256(data).hexdigest(),
            sha256(data.replace(b"\r\n", b"\n")).hexdigest(),
        ]:
            mismatch.append(path)
    return mismatch


def evidence():
    base = load("reports/audit/vivado-AE-routed.json")
    peer = load("reports/audit/vivado-AE-peer.json")
    trials = load("reports/audio_quality/S029.json")
    assert base["part"] == peer["part"] == "xc7a200tfbg484-2"
    assert base["stages"]["route"]["artifact_sha256"] == peer["sha256"]["parent_route"]
    assert 1e9 / peer["clocks"]["core_clk"]["period_ns"] == CLOCK
    assert not changed(trials["sha256"])
    resources = base["post_route"]["resources"]
    assert resources["Block RAM Tile"] == {"used": 131.5, "available": 365}
    assert resources["DSPs"] == {"used": 251, "available": 740}
    rtl = {p: h for p, h in base["inputs"].items() if p.startswith("rtl/")}
    diff = changed(rtl)
    assert sorted(diff) == sorted(FROZEN)
    assert all(sha256(source(ROOT / path).read_bytes()).hexdigest() == rtl[path] for path in diff), (
        "Re-check the AE baseline before changing the estimate"
    )
    assert (
        "betty_fabric #(184,14,180)" in (ROOT / "rtl/mixer/system_mixer.v").read_text()
    )
    return {
        "part": base["part"],
        "route": peer["sha256"]["parent_route"],
        "rtl_checked": len(rtl),
        "rtl_different": diff,
        "resources": resources,
        "parallel_peer_only": peer["timing"]["overall"],
    }, trials["rates"]


def routing(local, usb=0, remote=0):
    """Dense scene. Every audible source to both mains and every output FLEX."""
    sources = (
        list(range(12, 12 + local))
        + list(range(24, 24 + usb))
        + list(range(36, 36 + remote))
    )
    assert 0 <= local <= 12 and 0 <= usb <= 12 and 0 <= remote <= 60
    send = [(i, 0.01) for i in sources]
    rows = {"main L": send, "main R": send}
    for i in range(12):
        rows[f"flex {i + 1:02d}"] = [] if i < local else send
    graph = compile_graph(rows, available=range(180), budget=2048)
    try:
        checked = compile_graph(rows, available=range(180), budget=184)
    except ValueError as err:
        if str(err) != "Overbooked route table":
            raise
        admitted = False
    else:
        mix = checked.mix({i: 1 << 24 for i in sources})
        assert all(not (partial or clip) for _, partial, clip in mix)
        assert sum(v != 0 for v, _, _ in mix) == (14 - local if sources else 0)
        admitted = True
    assert admitted == (graph.ticks <= 184)
    return {
        "local": local,
        "usb": usb,
        "linked": remote,
        "terms": len(graph.words),
        "clocks": graph.ticks,
        "admitted": admitted,
    }


def optional_models(rows):
    data = {item["name"]: item for item in rows}
    costs = {}
    for name in ("feedback_suppression", "denoise", "acoustic_cancellation"):
        item = data[name]
        model = item["model"]
        costs[name] = (model["ramb36_equivalents"], model["clock_slots_per_sample"])
    return costs


def phones_review():
    """Fail if a later schematic or FPGA change breaks the cue handoff."""
    with (ROOT.parent / "hardware/studio/MAIN/handoff/terminals.csv").open(
        encoding="utf-8-sig"
    ) as stream:
        pins = {
            (r["Reference"], int(r["Pad"])): r
            for r in csv.DictReader(stream)
            if r["Reference"] in ("U33", "U82", "U242", "U243", "U244", "U245", "U246")
        }

    def path(net, *endpoints):
        rows = [pins[endpoint] for endpoint in endpoints]
        assert all(r["Connection"] == "connected" for r in rows), net
        assert len({r["Net"] for r in rows}) == 1 and rows[0]["Net"].split("/")[-1] == net, net

    cue = {}
    for pad, pin in enumerate(("OUT8N", "OUT8P", "OUT7N", "OUT7P"), 24):
        assert pins["U33", pad]["PinName"].split("_")[0] == pin
        channel, leg = pin[3:]
        side, ref = {"7": ("L", "U244"), "8": ("R", "U245")}[channel]
        path(f"CUE_{side}_{leg}", ("U33", pad), (ref, 2 if leg == "N" else 6))
        cue[pin] = pad
    path("LINE_REQ", ("U82", 18), ("U246", 1))
    path("HP_REQ", ("U82", 19), ("U246", 5))
    path("OUT_PERMIT", ("U246", 2), ("U246", 6))
    path("LINE_EN", ("U246", 7), *(("U242", n) for n in (6, 7, 14, 15)))
    path("PHONES_EN", ("U246", 3), ("U243", 8))
    assert (
        "{48'b0,outputs[335:288],flex_playback}"
        in (ROOT / "rtl/top/betty_system.v").read_text()
    )
    assert "{cue,outputs[335:288],flex_playback}" in (ROOT / "rtl/top/betty_system.v").read_text()
    return {"U33_cue": cue, "live_cue_slots": [14, 15],
            "separate_schematic_enables": True, "physical_cue_tested": False}


def bank(total):
    return {
        "tiles": total,
        "use_percent": round(100 * total / 365, 2),
        "under_review_line": total <= 255,
        "within_device": total <= 365,
    }


def bus(rate, mhz, size=64, streams=22, stall_us=0):
    """One output deadline every size/4 samples. Charge simultaneous cold starts.
    Each circular delay may straddle two read lines. All writes aligned. No sharing.
    """
    words = size // 4
    write, read, cs = BURSTS[size]
    assert cs / mhz < 4
    guard = 36
    assert max(read, write) <= size // 2 + guard
    shortest = (mhz * 1_000_000 * words) // rate
    available = shortest * 4 // 5
    cost = size // 2 + guard
    required = streams * 3 * cost
    # One non-preemptible 128-byte low priority burst at the release boundary.
    carry = 64 + guard
    last = required + carry + stall_us * mhz
    # Each epoch has the same relative deadline, so latest completion bounds
    # every permutation. Compute actual per-stream misses for an injected stall.
    misses = sum(
        carry + stall_us * mhz + 3 * cost * (i + 1) > shortest for i in range(streams)
    )
    return {
        "rate": rate,
        "mhz": mhz,
        "line_bytes": size,
        "requests": streams * 3,
        "budget_clocks": available,
        "last_completion": last,
        "missed_streams": misses,
        "margin_us_to_80pct": round((available - last) / mhz, 3),
        "payload_MB_s": rate * streams * 12 / 1e6,
        "admit": last <= available,
        "blackout_us": stall_us,
    }


def live(rate, detectors, cost, base):
    # Ten biquads per row. One product per issue, separate state moves and control.
    # One lane interleaves two rows, with an extra peak ceiling per row.
    lane_cost = 2 * (10 * (5 + ceil(13 / 2) + 4) + 64)
    capacity = (CLOCK // rate) * 4 // 5
    notch_ram, notch_slots = cost["feedback_suppression"]
    # Decimate copies for analysis only. Use native rate for all audible paths.
    taps = {48000: 0, 96000: 63, 192000: 127}[rate]
    analysis = detectors * (notch_slots + 2 * taps + 32)
    analysis_cap = (CLOCK // 48000) * 4 // 5
    detector_lanes = ceil(analysis / analysis_cap)
    # Assign whole detectors and check packing, not just average consumption.
    assert (
        ceil(detectors / detector_lanes) * (notch_slots + 2 * taps + 32) <= analysis_cap
    )
    # 12 x 100 ms alignment, 2 x 1 s delay, 8 x 150 ms room lines.
    lines = [rate // 10] * 12 + [rate] * 2 + [rate * 15 // 100] * 8
    payload = sum(ceil(n / 16) * 64 for n in lines)
    # Two tiles per output lane. Four buffer tiles, four short FX state tiles,
    # one additional staging tile per selected detector plus the S029 reservation.
    ram = base + C1_ALLOWANCE + 2 * OUTPUT_LANES + 4 + 4 + detectors * (notch_ram + 1)
    # Sensitivity case retaining the earlier fixed PA estimate (+32, half tile)
    # and twelve separate AUX 24 x 18 gain multipliers. No combined mapping yet.
    dsp = 251 + 4 * (OUTPUT_LANES + 1 + detector_lanes)
    return {
        "rate": rate,
        "detectors": detectors,
        "bram": bank(ram),
        "output_slots_per_lane": lane_cost,
        "fx_slot_allowance": 400,
        "budget_per_lane": capacity,
        "analysis_slots": analysis,
        "analysis_lanes": detector_lanes,
        "analysis_budget_per_lane": analysis_cap,
        "minimum_total_dsp": dsp,
        "with_pa_and_aux": {"bram": bank(ram + 0.5), "dsp": dsp + 32 + 12},
        "delay_bytes": payload,
        "u6_percent": round(payload * 100 / (8 * MIB), 2),
        "screen_pass": max(lane_cost, 400) <= capacity
        and ram + 0.5 <= 255
        and dsp + 44 <= 518
        and bus(rate, 100)["admit"]
        and payload <= 8 * MIB * 0.8,
    }


def speech(mics, base, denoise_ram, spill=False):
    # Separate 48 kHz uplink. 1 mono playback reference, 20 x 256 samples.
    # Fast state in 1024 x 32 blocks. One shared history, two models per mic.
    n, k, hop = 512, 20, 256
    bins = n // 2 + 1
    tiles = ceil(2 * k * bins / 1024)
    # Planned scratch covers normalization, time and complex buffers, error,
    # windows and staged results. Allow a second bank for external transfers.
    state = tiles * (1 + (1 if spill else 2) * mics) + 4 + (8 if spill else 6) * mics
    ram = base + C1_ALLOWANCE + 2 * OUTPUT_LANES + denoise_ram + state
    # Two estimates, one gradient per bin, 12 products and 24 state accesses.
    # One reference FFT. Per mic two estimates, error, two constraint transforms.
    # Allow scalar operations, divisions, selection, full foreground copy every hop.
    transform = 4 * n * 9 + 4 * n
    shared = transform + k * bins * 6
    channel = 5 * transform + k * bins * (12 + 12 + 4) + bins * 64 + hop * 16
    budget = (CLOCK * hop // 48000) * 4 // 5
    # Stream one coefficient bank twice if spilling. Pad each partition to lines.
    lines = ceil(2 * 4 * bins / 128) * k * mics if spill else 0
    transfer = 2 * lines * (64 + 36)
    # Serial order worst case. Read, then concurrent mic engines, then update.
    transfer_core = ceil(transfer * CLOCK / 100_000_000)
    spent = shared + channel + transfer_core
    return {
        "mic_count": mics,
        "u6_for_foreground": spill,
        "bram": bank(ram),
        "payload_MB_s": 2 * lines * 128 * 48000 / hop / 1e6,
        "clocks_worst_case": spent,
        "clocks_budget": budget,
        "minimum_total_dsp": 251
        + 4 * (OUTPUT_LANES + mics + 1),  # one extra denoise lane
        "screen_pass": ram <= 255 and spent <= budget,
        "hop_ms": round(1000 * hop / 48000, 4),
    }


def study():
    measured, rates = evidence()
    base = measured["resources"]["Block RAM Tile"]["used"]
    cost = optional_models(rates["48000"]["trials"])
    dense = []
    for rate in RATES:
        trial = optional_models(rates[str(rate)]["trials"])
        dense.append(
            {
                "rate": rate,
                "three_algorithms_12_mics_short_echo_only": bank(
                    base + 12 * sum(v[0] for v in trial.values())
                ),
            }
        )
    live_cases = [live(r, d, cost, base) for r in RATES for d in (2, 4)]
    interfaces = [bus(r, f) for r in RATES for f in (50, 75, 100, 125)]
    negative = bus(96000, 100, stall_us=200)
    assert negative["missed_streams"] == 22 and not negative["admit"]
    assert all(row["screen_pass"] for row in live_cases if row["detectors"] == 2)
    assert not bus(192000, 50)["admit"] and bus(192000, 100)["admit"]
    assert all(
        not r["three_algorithms_12_mics_short_echo_only"]["within_device"]
        for r in dense
    )
    mixes = [routing(i) for i in range(13)]
    assert max(m["terms"] for m in mixes) == 56
    assert routing(8, 2)["admitted"] and not routing(0, 0, 12)["admitted"]
    return {
        "scope": "Budget only. No audio timing, electronics, RAM PHY or release qualification.",
        "baseline": measured,
        "phones": phones_review(),
        "reference_model_comparison": dense,
        "local_splits": mixes,
        "scenes": [
            routing(8, 2),
            routing(8, 0, 4),
            routing(8, 0, 12),
            routing(0, 0, 12),
        ],
        "live": live_cases,
        "burst_clocks": {
            str(s): {
                "write": w,
                "read": r,
                "cs_low": c,
                "reserved_MB_s_at_100MHz": round(80 * s / (s // 2 + 36), 3),
            }
            for s, (w, r, c) in BURSTS.items()
        },
        "memory": interfaces,
        "blocked_memory": negative,
        "conference": [
            speech(m, base, cost["denoise"][0], spill)
            for m in (1, 2, 4, 12)
            for spill in (False, True)
        ],
    }


def chart(report):
    resources = report["baseline"]["resources"]
    proposal = next(
        x for x in report["live"] if x["rate"] == 96000 and x["detectors"] == 2
    )
    live_data = proposal["with_pa_and_aux"]
    scene = report["scenes"][0]
    bits = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="478" viewBox="0 0 1080 478">',
        "<title>BETTY live mixer capacity study at 96 kHz</title>",
        '<rect width="1080" height="478" rx="20" fill="#101820"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#eef6fa">',
    ]

    def label(x, y, value, size=20, color="#edf4f8", weight=400):
        bits.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{value}</text>'
        )

    teal, blue, amber = "#60dec8", "#7bc8ff", "#ffc278"
    label(
        42,
        49,
        "BETTY  /  LIVE SOUND  ·  96 kHz  ·  XC7A200T",
        20,
        teal,
        700,
    )
    label(42, 103, "Eight inputs, four monitors and stereo playback", 38, weight=700)
    label(42, 145, "Measured mixer prototype", 21, teal, 600)
    label(374, 145, "Proposed additions", 21, blue, 600)
    label(720, 145, "70% planning threshold", 21, amber, 600)
    for y, name, key, estimate in [
        (202, "DSP blocks", "DSPs", live_data["dsp"]),
        (264, "Internal RAM", "Block RAM Tile", live_data["bram"]["tiles"]),
    ]:
        total, used = resources[key]["available"], resources[key]["used"]
        x, w = 234, 564
        for fraction, color in [
            (1, "#304354"),
            (estimate / total, blue),
            (used / total, teal),
        ]:
            bits.append(
                f'<rect x="{x}" y="{y - 18}" width="{w * fraction:.1f}" height="22" fill="{color}"/>'
            )
        bits.append(
            f'<path d="M{x + 0.7 * w} {y - 26}v38" stroke="{amber}" stroke-width="3"/>'
        )
        label(42, y, name, 24, weight=600)
        label(
            826,
            y,
            f"{estimate:g} / {total}    {100 * estimate / total:.0f}%",
            23,
            weight=600,
        )
    bits.append('<path d="M42 308H1038" stroke="#435364"/>')
    for x, number, title in [
        (42, f"{scene['terms']} / 86", "Routing terms"),
        (390, f"{proposal['u6_percent']:.1f}%", "External RAM capacity"),
        (765, "2 buses", "Feedback analysis"),
    ]:
        label(x, 364, number, 36, weight=700)
        label(x, 397, title, 21, "#b7cad5")
    label(
        42,
        449,
        "Planning estimate including Main and AUX. See Live C1 for the implemented profile.",
        20,
        amber,
    )
    return "\n".join([*bits, "</g></svg>", ""])


if __name__ == "__main__":
    report = study()
    if sys.argv[1:] == ["--write"]:
        REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        FIGURE.write_text(chart(report), encoding="utf8")
    elif sys.argv[1:]:
        raise SystemExit("Usage: budget.py [--write]")
    else:
        assert FIGURE.read_text(encoding="utf8") == chart(report)
        assert report == json.loads(REPORT.read_text(encoding="utf8")), (
            "Stale budget report"
        )
    for row in report["live"] + report["conference"]:
        print(row)
    print("PASS 13 local splits, four extra scenes, memory overload and timing screens")
