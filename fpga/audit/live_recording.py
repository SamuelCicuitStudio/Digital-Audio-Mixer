# SPDX-License-Identifier: MIT
"""Check simultaneous studio recording and live output at the FPGA interfaces."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from ethernet import ethernet
from fixed_point.strip import Strip
from floating_point.strip import Controls, Curve, equalizer, preset
from pc_peer import Packet


def voice(rate):
    unity = [1 << 29, 0, 0, 0, 0]
    bands = [unity] * 12
    bands[2] = equalizer("peaking", rate, 3200, 1.1, -6)
    return preset(bands, Controls(attack=4096, release=512), Curve(-28, 4), count=12)


def vectors():
    return "".join(
        f"{word & 0xFFFFFFFF:08x}\n" for rate in (48000, 96000) for word in voice(rate)
    )


def dry(seq, ch):
    sample = 720001 + ch * 31949 + seq * 21337
    return -sample if (seq + ch) % 4 in (1, 2) else sample


def decode(row):
    data = bytes.fromhex(row)
    if len(data) != 64 or any(data[3::4]):
        raise ValueError("serial framing or padding")
    return [
        int.from_bytes(data[i : i + 3], "big", signed=True) for i in range(0, 64, 4)
    ]


def process(rate):
    strip = Strip(voice(rate))
    samples = {}
    for seq in range(1, 32):
        result, _, gain, clip, eq, _ = strip.apply(dry(seq, 0), 0)
        if clip:
            raise ValueError("unexpected clipping")
        samples[seq] = (result, eq, gain)
    return samples


def check(lines):
    records = {}
    monitors = {}
    for line in lines:
        if line.startswith("M "):
            _, mode, index, number, host, output = line.split()
            point = int(mode), int(index), int(number)
            if point in monitors:
                raise ValueError(("duplicate monitor", point))
            monitors[point] = int(host), output
            continue
        kind, index, number, *words = line.split()
        key = kind, int(index), int(number)
        if key in records:
            raise ValueError(("duplicate", key))
        records[key] = words
    report = {}
    for index, rate in enumerate((48000, 96000)):
        processed = process(rate)
        active = muted = reduced = different = eq_changes = 0
        for n in range(8, 32):
            raw = [dry(n - 3, c) for c in range(8)]
            wet, eq, gain = processed[n - 3]
            serial, outputs = records.pop(("A", index, n))
            if decode(serial) != raw + [0] * 8:
                raise ValueError(("USB", rate, n, decode(serial), raw))
            # The master output inhibit is sampled on the previous enqueue.
            if 16 <= n - 1 < 20:
                expected = [0] * 16
                muted += 1
            else:
                expected = [0] * 8 + [
                    raw[0],
                    round(wet / 4),
                    round((raw[0] + raw[1]) / 2),
                    raw[1],
                    wet,
                    round(wet / 2),
                    0,
                    0,
                ]
                active += 1
                reduced += gain < 32768
                different += wet != raw[0]
                eq_changes += eq != raw[0] * 16
            if decode(outputs) != expected:
                raise ValueError(("DAC", rate, n, decode(outputs), expected))
            # Both offline cases must present exactly the connected DAC frame,
            # including sign bits, inhibited outputs, unused slots and padding.
            for mode in (1, 2):
                online, frame = monitors.pop((mode, index, n))
                if online != int(mode == 2 and n < 12) or frame != outputs:
                    raise ValueError(("monitor", rate, n, mode))
            (packet,) = records.pop(("N", index, n))
            channels = tuple([dry(n - 2, c) for c in range(8)] + [0] * 64)
            frame = ethernet(Packet(1, 7, n, n, rate, 72, channels))
            if bytes.fromhex(packet) != frame:
                raise ValueError(
                    ("NETWORK", rate, n, packet[148:180], frame[74:90].hex())
                )
        if (active, muted, reduced, different, eq_changes) != (20, 4, 20, 20, 20):
            raise ValueError((rate, active, muted, reduced, different, eq_changes))
        report[rate] = {
            "live_frames": active,
            "output_inhibit_frames": muted,
            "eq_changed_live_frames": eq_changes,
            "compressor_reduced_live_frames": reduced,
            "main_left_differs_from_dry": different,
            "raw_samples_checked_per_recording_path": 8 * (active + muted),
            "network_frames": active + muted,
            "no_host_dac_frames": active + muted,
            "disconnect_dac_frames": active + muted,
            "disconnect_tick": 12,
            "dac_bits_matched_against_connected": 2 * 512 * (active + muted),
            "serial_bits_checked_per_path": 512 * (active + muted),
        }
    if records or monitors:
        raise ValueError("unexpected records")
    return report


def damaged(lines):
    # Replace one raw vocal with the processed sample at the same source time.
    # Rebuild the packet including checksums so only PCM content gives it away.
    for kind, tick, expected in (
        ("A", 8, "USB"),
        ("A", 17, "DAC"),
        ("N", 8, "NETWORK"),
    ):
        copy = lines[:]
        i = next(
            i for i, row in enumerate(lines) if row.startswith(f"{kind} 0 {tick} ")
        )
        words = copy[i].split()
        if expected == "USB":
            words[3] = words[4][96:104] + words[3][8:]
        elif expected == "DAC":
            words[4] = words[4][:96] + "00000100" + words[4][104:]
        else:
            channels = [dry(tick - 2, c) for c in range(8)] + [0] * 64
            channels[0] = process(48000)[tick - 2][0]
            words[3] = ethernet(
                Packet(1, 7, tick, tick, 48000, 72, tuple(channels))
            ).hex()
        copy[i] = " ".join(words)
        try:
            check(copy)
        except ValueError as e:
            if e.args[0][:3] != (expected, 48000, tick):
                raise
        else:
            raise ValueError("accepted a corrupted " + expected + " sample")

    # Independently change each active physical output immediately after
    # service loss. A dropped local sample must not hide behind host status.
    for mode in (1, 2):
        i = next(i for i, row in enumerate(lines) if row.startswith(f"M {mode} 1 13 "))
        for slot in range(8, 14):
            copy = lines[:]
            fields = copy[i].split()
            data = bytearray.fromhex(fields[-1])
            data[4 * slot + 2] ^= 1
            fields[-1] = data.hex()
            copy[i] = " ".join(fields)
            try:
                check(copy)
            except ValueError as exc:
                if exc.args[0] != ("monitor", 96000, 13, mode):
                    raise
            else:
                raise ValueError(("changed local output accepted", mode, slot))


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def review(folder):
    sources = [
        "audit/live_recording.v",
        "simulation/system.f",
        *(
            row
            for row in Path("simulation/system.f").read_text().splitlines()
            if row.startswith("rtl/")
        ),
    ]
    if (folder / "sources").read_text().splitlines() != [
        sha(p) + "  " + p for p in sources
    ]:
        raise ValueError("source mismatch")
    engines = []
    for root, name in ((folder, "Verilator"), (folder / "iv", "Icarus Verilog")):
        if (root / "voice.hex").read_bytes() != vectors().encode():
            raise ValueError("settings mismatch")
        log = (root / "run.log").read_text()
        version = (root / "version").read_text().splitlines()[0]
        if (
            name not in version
            or log.splitlines()[0] != "PASS live_recording rates=2 modes=3 ticks=192"
            or "FAIL" in log
        ):
            raise ValueError("incomplete " + name)
        engines.append(version)
    trace = folder / "capture.log"
    if trace.read_bytes() != (folder / "iv/capture.log").read_bytes():
        raise ValueError("simulators disagree")
    rows = trace.read_text().splitlines()
    summary = check(rows)
    damaged(rows)
    return {
        "scope": "One unlinked FPGA. Eight inputs. Main L and R use the processed vocal at unity and half gain. AUX 1 pre-strip vocal, AUX 2 processed at quarter gain, AUX 3 half vocal plus half line input, AUX 4 line input alone.",
        "monitor_modes": "Recording throughout, both hosts absent from reset, then separate run with both hosts lost at tick 12. Host loss removes attachment, USB clock, carrier, session and heartbeat. Analog input samples and converter clock continue.",
        "processing": "3.2 kHz peaking EQ, -6 dB, Q 1.1. Compressor threshold -28 dBFS, ratio 4 to 1. Outputs inhibited at ticks 16 through 19.",
        "exclusions": "No USB host, Ethernet PHY, DAW, real converters, physical latency measurement or independent clock drift.",
        "rates_hz": summary,
        "simulators": engines,
        "rejected": [
            "processed USB sample",
            "processed NETWORK sample with valid checksums",
            "nonzero muted Main L",
            "single-bit change on each of four AUX and two Main outputs in both offline cases",
        ],
        "connected_trace_sha256": hashlib.sha256(
            ("".join(row + "\n" for row in rows if not row.startswith("M "))).encode()
        ).hexdigest(),
        "trace_sha256": sha(trace),
        "preset_sha256": sha(folder / "voice.hex"),
        "inputs_sha256": {
            p: sha(p)
            for p in [
                *sources,
                "audit/live_recording.py",
                "audit/live_recording.sh",
                *(
                    "reference_models/" + f + ".py"
                    for f in (
                        "fixed_point/arithmetic",
                        "fixed_point/filters",
                        "fixed_point/strip",
                        "floating_point/design",
                        "floating_point/strip",
                        "ethernet",
                        "pc_peer",
                    )
                ),
            ]
        },
    }


if __name__ == "__main__":
    base = Path(sys.argv[2])
    if sys.argv[1] == "generate":
        (base / "voice.hex").write_bytes(vectors().encode())
    elif sys.argv[1] == "review":
        result = review(base)
        (base / "report.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        print("PASS live recording comparison", result["rates_hz"])
    else:
        raise ValueError("expected generate or review")
