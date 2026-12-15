# SPDX-License-Identifier: MIT
"""Check USB 03 in two existing AUX mixes while only one send fades out."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from control import ROWS, compile_line
from fixed_point.fabric import checksum
from live_recording import decode, dry, process, vectors
from scene_session import SceneSession

RATES = (48000, 96000)
MASKS = {0: 255}


def scene(drummer):
    rows = {key: [] for key in ROWS}
    rows["Main L"] = [(12, 0.5)]
    rows["Main R"] = [(1, 0.5)]
    rows["FLEX 9"] = [(12, 0.5), (1, 0.125), (26, 10 ** (-12 / 20))]
    rows["FLEX 10"] = [(0, 0.25), (1, 0.25)]
    if drummer:
        rows["FLEX 10"].append((26, 10 ** (-24 / 20)))
    rows["FLEX 11"] = [(0, 1)]
    rows["FLEX 12"] = [(1, 1)]
    return {0: rows}


def commands(rate):
    old = scene(True)
    plans, warnings = compile_line(MASKS, 0, old, rate=rate)
    words = plans[0].words
    if len(words) != 18 or warnings:
        raise ValueError("unexpected initial mix")
    writes = [(0x900, 0), *((0x901, x) for x in words), (0x902, checksum(words))]
    session = SceneSession(
        epoch=1,
        generation=1,
        settled_frame=5,
        active=old,
        masks=MASKS,
        gateway=0,
        rate=rate,
        commit_lead=2,
    )
    pending, warnings = session.stage(scene(False), now=6, target=12)
    commit = session.release(pending, now=7)
    if len(pending[0].writes) != 20 or len(commit[0].writes) != 1 or warnings:
        raise ValueError("unexpected transition")
    writes.extend(pending[0].writes + commit[0].writes)
    return "".join(f"{a:04x}{d:08x}\n" for a, d in writes)


def backing(seq, ch):
    if ch == 2 and seq in (7, 8):
        return 0
    x = 1849571 + seq * 23081 + ch * 51091
    return -x if (seq + ch) % 3 else x


def frames(fn):
    # Nonzero padding and nonzero unused input slots test masking.
    return "".join(
        "".join(f"{fn(n, ch) & 0xFFFFFF:06x}a5" for ch in range(16)) + "\n"
        for n in range(32)
    )


def stimulus():
    writes = commands(RATES[0])
    if commands(RATES[1]) != writes:
        raise ValueError("different scene writes")
    return {
        "voice.hex": vectors(),
        "commands.hex": writes,
        "inputs.hex": frames(dry),
        "playback.hex": frames(backing),
    }


def expected(rate):
    wet = process(rate)
    for n in range(8, 32):
        seq = n - 3
        raw = [dry(seq, c) for c in range(8)]
        track = backing(seq, 2)
        voice = wet[seq][0]
        # Derive the expected signal independently of the compiled rows.
        # First round Q5.27 sums, blend the two complete buses, then PCM24.
        # Steps 1..16 reach the DAC two ticks after generation changes.
        step = max(0, min(16, n - 13))
        singer = 8 * voice + 2 * raw[1] + round(track * 8231 / 2048)
        local = 4 * (raw[0] + raw[1])
        old = local + round(track * 2068 / 2048)
        drum = round(((16 - step) * old + step * local) / 16)
        outputs = [0] * 8 + [
            round(singer / 16),
            round(drum / 16),
            raw[0],
            raw[1],
            round(voice / 2),
            round(raw[1] / 2),
            0,
            0,
        ]
        yield n, raw + [0] * 8, outputs


def compare(lines, reference):
    if len(lines) != len(reference):
        raise ValueError("incomplete trace")
    for line, (index, tick, capture, dac) in zip(lines, reference, strict=True):
        r, n, a, b = line.split()
        if (int(r), int(n)) != (index, tick):
            raise ValueError("unexpected order")
        for name, observed, wanted in (
            ("USB", decode(a), capture),
            ("DAC", decode(b), dac),
        ):
            if observed != wanted:
                raise ValueError((name, index, tick, observed, wanted))


def challenge(lines, reference):
    # Change only one audio bit at valid framing. Cover both destinations,
    # both Main channels, other AUXes, the dry capture and inactive slots.
    checks = 0
    for tick in (8, 10, 14, 21, 29, 31):
        for index in range(2):
            i = index * 24 + tick - 8
            for field, slots in ((2, (0, 1, 7, 8)), (3, range(7, 15))):
                for slot in slots:
                    copy = lines[:]
                    parts = copy[i].split()
                    data = bytearray.fromhex(parts[field])
                    data[4 * slot + 2] ^= 1
                    parts[field] = data.hex()
                    copy[i] = " ".join(parts)
                    try:
                        compare(copy, reference)
                    except ValueError as error:
                        if error.args[0][:3] != (
                            "USB" if field == 2 else "DAC",
                            index,
                            tick,
                        ):
                            raise
                        checks += 1
                    else:
                        raise ValueError("corruption accepted")
    return checks


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review(base):
    sources = {
        p: h
        for h, p in (
            line.split() for line in (base / "sources").read_text().splitlines()
        )
    }
    paths = {
        "audit/daw_sends.v",
        "simulation/system.f",
        *(
            p
            for p in Path("simulation/system.f").read_text().splitlines()
            if p.startswith("rtl/")
        ),
    }
    if sources.keys() != paths or any(digest(Path(p)) != h for p, h in sources.items()):
        raise ValueError("changed RTL or bench")
    for name, data in stimulus().items():
        for folder in (base, base / "iv"):
            if (folder / name).read_bytes() != data.encode():
                raise ValueError(("different stimulus", folder, name))
    reference = [
        (index, *sample)
        for index, rate in enumerate(RATES)
        for sample in expected(rate)
    ]
    for folder in (base, base / "iv"):
        log = (folder / "run.log").read_text()
        if log.splitlines().count(
            "PASS daw_sends rates=2 ticks=64 frames=48"
        ) != 1 or any(x in log for x in ("FAIL", "ERROR", "%Error")):
            raise ValueError(("failed run", folder))
        lines = (folder / "capture.log").read_text().splitlines()
        compare(lines, reference)
    if digest(base / "capture.log") != digest(base / "iv/capture.log"):
        raise ValueError("engine disagreement")
    models = [
        "control",
        "scene_session",
        "fixed_point/fabric",
        "fixed_point/arithmetic",
        "fixed_point/strip",
        "fixed_point/filters",
        "floating_point/design",
        "floating_point/strip",
        "ethernet",
        "pc_peer",
    ]
    for path in [
        "audit/live_recording.py",
        "audit/daw_sends.py",
        "audit/daw_sends.sh",
        *("reference_models/" + name + ".py" for name in models),
    ]:
        sources[path] = digest(Path(path))
    return {
        "scope": "One simulated BETTY with ideal serial clocks. Eight analog inputs, four wired AUXes and fixed Main. No USB host stack, device firmware, physical converters or hardware timing.",
        "engines": [
            (base / p).read_text().splitlines()[0] for p in ("version", "iv.version")
        ],
        "rates_hz": RATES,
        "computer_source": "USB 03",
        "send_levels_db": {"FLEX 9": -12, "FLEX 10": -24},
        "silent_backing_dac_frames": [10, 11],
        "fade_out": "FLEX 10 only, commit at tick 7 for tick 12, DAC frames 14 through 29 inclusive",
        "frames_per_rate": 24,
        "serial_bits_per_path_per_engine": len(reference) * 512,
        "mutated_audio_traces_rejected": challenge(lines, reference),
        "capture_sha256": digest(base / "capture.log"),
        "stimulus_sha256": {p: digest(base / p) for p in stimulus()},
        "inputs_sha256": sources,
    }


if __name__ == "__main__":
    mode, directory = sys.argv[1:]
    root = Path(directory)
    if mode == "generate":
        for file, content in stimulus().items():
            (root / file).write_bytes(content.encode())
    elif mode == "review":
        report = review(root)
        (root / "report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        print(
            "PASS DAC and dry capture",
            report["mutated_audio_traces_rejected"],
            "negative checks",
        )
    else:
        raise ValueError("expected generate or review")
