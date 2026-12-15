# SPDX-License-Identifier: MIT
"""Reconstruct source samples, strip states, pan sums and DAC pins offline."""

import runpy
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from ethernet import ethernet, management
from line_dsp import RATES, Strip, configuration, digest, signed_word
from pc_peer import Packet, pattern

ROOT = Path(__file__).resolve().parents[2]
MASK = 0xFFFFFF


def require(ok, why):
    if not ok:
        raise ValueError(why)


def stereo_model():
    # The production mono reference discards its right argument. As in
    # check.py, retain both histories for the output pair only.
    src = (ROOT / "reference_models/fixed_point/strip.py").read_text()
    old = "dry = [left, 0 if self.n == 12 else right]"
    require(src.count(old) == 1, "reference input selection")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "stereo.py"
        path.write_text(src.replace(old, "dry = [left, right]"), encoding="utf8")
        return runpy.run_path(str(path))["Strip"]


def source(dense, n, u, i):
    if n < 2 or (not dense and u < 5 and i >= 6):
        return 0
    if i == 0:
        return (u + 1) << 16
    value = 3101147 * i + 1717141 * u + (0 if i == 8 else 137191 * (n - 1))
    return signed_word(value, 0)


def mix(frame):
    # Flatten all 72 positions. No intermediate per-unit quantization.
    signals = [v for unit in frame for v in unit]
    left = sum(x * (512 + 128 * ((i * 13) % 29)) for i, x in enumerate(signals))
    right = sum(x * (384 + 128 * ((i * 17) % 31)) for i, x in enumerate(signals))
    values = [round(Fraction(x, 32768)) for x in [left, right]]
    left, right = [max(-8388608, min(8388607, x)) for x in values]
    return left, right, values != [left, right]


def check_network(encoded, n, dense, fs):
    # The MAC samples the prior aligned record at the next tick.
    data = [source(dense, n - 6, u, i) for u in range(6) for i in range(12)]
    if not dense:
        data[6] = pattern(2, n - 6, fs, 72).pcm[6]
    audio = ethernet(Packet(1, 7, n, n, fs, 72, tuple(data)))
    expected = audio + management()
    if encoded != expected:
        idx = next(
            (j for j, (a, b) in enumerate(zip(encoded, expected)) if a != b),
            min(len(encoded), len(expected)),
        )
        raise ValueError(
            (
                "network byte",
                n,
                idx,
                encoded[idx : idx + 8].hex(),
                expected[idx : idx + 8].hex(),
            )
        )


def check_wires(lanes, n, unit, history, mains):
    actual = []
    for word in lanes:
        for pos in range(8):
            slot = (word >> (32 * (7 - pos))) & 0xFFFFFFFF
            require(slot & 255 == 0, ("nonzero padding", n, unit, pos))
            actual.append(signed_word(slot >> 8, 0))
    # Outputs complete in frame n-2 and enqueue on n-1. The two spare
    # words on lane 1 stay at zero, including startup and other boxes.
    expected = [0] * 16
    if n >= 2:
        dac = history[n - 2][unit]
        expected[:12] = [signed_word(dac, i) for i in range(12)]
        expected[12:14] = mains[n - 2][unit]
    require(actual == expected, ("DAC", n, unit, actual, expected))
    return any(actual[12:14])


def grant_tick(pc):
    # Leader at position 2. The first tick after map acquisition is 6.
    # A remote grant waits for request coverage to the two endpoints
    # (max of 2 and 3 hops), then returns from the leader to that PC.
    return 6 if pc == 2 else 6 + max(2, 3) + abs(pc - 2)


def original_rows(unit, n, dense, pc, fs, wet):
    # The test's first 72 terms cancel pairwise. Two ordinary Main rows
    # remain observable even though only the new PA pair feeds the DAC.
    rows = [0] * 14
    if n >= 10:
        rows[12] = 65536 - 8192 * max(0, min(16, n - 27))
        rows[13] = 6 * 65536
    if not dense and unit < 5:
        # PC slot 6 follows one extra tick of endpoint startup and
        # traverses the five-tick alignment of a six-member line.
        if n >= grant_tick(pc) + 6:
            rows[6] = pattern(2, n - 5, fs, 72).pcm[6]
        # Only the serving unit may deliver USB playback, including boot.
        if unit == pc and n >= grant_tick(pc) + 2:
            rows[7] = 0x300000
        rows[8:12] = wet[2:6]
    return rows


def verify_file(folder, dense):
    lines = (folder / "run.log").read_text().splitlines()
    require(
        len(lines) >= 10
        and lines[9] == "PASS full_line rounds=9 checks=2808"
        and not any("FAIL" in ln or "ERROR" in ln for ln in lines),
        "full line run",
    )
    events = iter((folder / "pa.log").read_text().splitlines())
    strips = iter((folder / "strip.log").read_text().splitlines())
    counts = Counter()
    pa_model = stereo_model()
    observed = set()
    for scenario in range(9):
        fs = RATES[scenario // 3]
        pc = [0, 2, 5][scenario % 3]
        owner = [3, 5, 1, 4, 0, 2][scenario % 6]
        require(pc != owner, "roles coincident")
        require(
            lines[scenario] == f"LINE rate={fs} pc={pc} frames=76 checked=312 peak=616",
            "missing load",
        )
        banks = [configuration(fs, i) for i in range(12)]
        model = [[Strip(cfg) for cfg in banks] for _ in range(6)]
        main = pa_model(banks[0])
        wet_history, dacs, mains = [], [], []
        live = set()
        for n in range(76):
            ctx = (scenario, n)
            if n:
                for u in range(6):
                    kind, s, t, k, a, b = next(events).split()
                    require(
                        kind == "WIRE" and (int(s), int(t), int(k)) == (*ctx, u),
                        ("sample order", ctx, u),
                    )
                    audio = check_wires([int(a, 16), int(b, 16)], n, u, dacs, mains)
                    counts["dac_slot_checks"] += 16
                    counts["main_with_signal"] += int(audio)
                    require(audio == (u == owner and n >= 13), ("PA activity", ctx, u))
                    if audio:
                        observed.add(owner)
            kind, s, t, g, p, active, done, total, pair, held, acquired, elapsed = next(
                events
            ).split()
            require(
                kind == "PA" and (int(s), int(t), int(g), int(p)) == (*ctx, pc, owner),
                ("roles", ctx),
            )
            require(int(active, 16) == (63 if n >= 5 else 0), ("lock", ctx))
            require(
                int(done, 16) == int(acquired, 16) == (1 << owner if n >= 11 else 0),
                ("delivery", ctx),
            )
            outputs = [(0, 0)] * 6
            if n >= 11:
                left, right, clip = mix(wet_history[n - 6])
                code = (int(clip) << 48) | ((left & MASK) << 24) | (right & MASK)
                require(int(total, 16) == code, ("wide sum", ctx, total, hex(code)))
                a, b, gain, over, *_ = main.apply(left, right, mix=32)
                result = (
                    (int(over) << 65) | (gain << 48) | ((a & MASK) << 24) | (b & MASK)
                )
                require(int(pair, 16) == result, ("pair", ctx, pair, hex(result)))
                require(int(held, 16) == ((b & MASK) << 24) | (a & MASK), ("held", ctx))
                require(int(elapsed) == 210, ("cycle", ctx))
                outputs[owner] = (a, b)
                counts["pa_pairs"] += 1
                counts["sum_saturation"] += int(clip)
                counts["pair_overload"] += int(over)
                counts["reduced_gain"] += int(gain < 32768)
            else:
                require(
                    all(int(x, 16) == 0 for x in (total, pair, held, elapsed)),
                    ("startup", ctx),
                )
            mains.append(outputs)
            if n >= 24:
                kind, s, t, payload = next(events).split()
                require(
                    kind == "NET" and (int(s), int(t)) == ctx, ("ethernet order", ctx)
                )
                check_network(bytes.fromhex(payload), n, dense, fs)
                counts["network_intervals"] += 1
            wet_history.append([])
            dacs.append([])
            for u in range(6):
                kind, s, t, k, flags, stats = next(events).split()
                require(
                    kind == "Q" and (int(s), int(t), int(k)) == (*ctx, u),
                    ("queues", ctx),
                )
                errors = int(flags, 16)
                totals = int(stats, 16)
                adc = totals & ((1 << 160) - 1)
                usb = totals >> 160
                # No startup traffic on a different unit, including the
                # leader while it waits for a remote request.
                start = grant_tick(pc)
                capture = u == pc and n >= start
                playback = capture and n > start
                expected_errors = 1 | (int(capture) << 7) | (int(playback) << 5)
                require(
                    errors == expected_errors
                    and adc == min(2, n + 1)
                    and usb == ((int(capture) << 64) | int(playback)),
                    ("queue", ctx, u, flags, stats),
                )
                if n >= 24:
                    counts["steady_queue_checks"] += 1
                counts["all_queue_checks"] += 1
                s, t, k, x, wet, gains, dac = next(strips).split()
                require((int(s), int(t), int(k)) == (*ctx, u), ("strip order", ctx))
                raw, processed, levels, image = [
                    int(v, 16) for v in (x, wet, gains, dac)
                ]
                local = []
                for i, state in enumerate(model[u]):
                    sample = source(dense, n, u, i)
                    require(signed_word(raw, i) == sample, ("ADC", ctx, u, i))
                    if sample:
                        live.add((u, i))
                    y, _, gain, *_ = state.apply(sample, 0, mix=32)
                    require(
                        signed_word(processed, i) == y
                        and (levels >> (17 * i)) & 0x1FFFF == gain,
                        ("strip", ctx, u, i),
                    )
                    counts["strip_checks"] += 1
                    local.append(y)
                rows = original_rows(u, n, dense, pc, fs, local)
                expected = sum((v & MASK) << (24 * i) for i, v in enumerate(rows))
                require(image == expected, ("row", ctx, u, hex(image), hex(expected)))
                counts["original_rows"] += len(rows)
                if not dense and u < 5:
                    counts["processed_send_checks"] += 4
                counts["usb_samples_before_remote_grant"] += int(
                    u != pc and bool(rows[7])
                )
                wet_history[-1].append(local)
                dacs[-1].append(expected)
        require(len(live) == (72 if dense else 42), ("coverage", scenario))
    require(observed == set(range(6)) and counts["reduced_gain"], "PA coverage")
    require(next(events, None) is None and next(strips, None) is None, "extra records")
    return {
        "live_inputs": 72 if dense else 42,
        **counts,
        "files": {name: digest(folder / name) for name in ["strip.log", "pa.log"]},
    }


def manifest(path, base):
    hashes = {}
    for record in path.read_text().splitlines():
        sha, name = record.split()
        require(name not in hashes and digest(base / name) == sha, ("stale file", name))
        hashes[name] = sha
    require(hashes, "empty manifest")
    return hashes


def corruptions(folder):
    # Mutate a copied trace only. A missing trailing log line or unrelated
    # failure must not count as detection of the intended error.
    cases = [
        ("PA 0 11 ", 4, 1, "roles"),
        ("PA 0 11 ", 7, 1, "wide sum"),
        ("PA 0 11 ", 8, 1 << 48, "pair"),
        ("WIRE 0 13 3 ", 5, 1 << 104, "DAC"),
        ("WIRE 0 13 1 ", 4, 1, "nonzero padding"),
        ("NET 0 24 ", 3, 1 << 624, "network byte"),
        ("Q 0 24 2 ", 5, 1, "queue"),
        ("0 2 4 ", 3, 1, "ADC"),
        ("0 2 4 ", 4, 1, "strip"),
        ("0 7 2 ", 6, 1 << 168, "row"),
    ]
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("run.log", "pa.log", "strip.log"):
            (work / name).write_bytes((folder / name).read_bytes())
        for prefix, col, mask, reason in cases:
            name = "strip.log" if prefix[0].isdigit() else "pa.log"
            records = (folder / name).read_text().splitlines()
            for j, row in enumerate(records):
                tokens = row.split()
                if " ".join(tokens).startswith(prefix):
                    tokens[col] = f"{int(tokens[col], 16) ^ mask:0{len(tokens[col])}x}"
                    records[j] = " ".join(tokens)
                    break
            else:
                raise ValueError(("missing mutation target", prefix))
            (work / name).write_text(
                "\n".join(records) + "\n", encoding="ascii", newline="\n"
            )
            try:
                verify_file(work, False)
            except ValueError as exc:
                if exc.args[0][0] != reason:
                    raise
            else:
                raise ValueError(("mutation missed", reason))
            (work / name).write_bytes((folder / name).read_bytes())
    return [case[3] for case in cases]


def evaluate(folder):
    from stage import prepare

    hashes = manifest(folder / "sources", ROOT)
    inputs = manifest(folder / "inputs", folder)
    require(
        set(inputs)
        == {"profiles.hex", "trial_top.v", "tb_line_dsp.v", "line.hex", "system.arp"},
        "generated input set",
    )
    with TemporaryDirectory() as td:
        target = Path(td)
        prepare(target)
        for name in ("profiles.hex", "trial_top.v", "tb_line_dsp.v"):
            require(digest(target / name) == inputs[name], ("generated file", name))
    for name in ("profiles.hex", "line.hex", "system.arp"):
        require(digest(folder / "dense" / name) == inputs[name], ("dense copy", name))
    raw = b"".join(
        ethernet(pattern(2, n + 1, fs, 72)) for fs in RATES for n in range(76)
    )
    for name, expected in (("line.hex", raw), ("system.arp", management()[8:-4])):
        require(
            bytes(int(b, 16) for b in (folder / name).read_text().split()) == expected,
            name,
        )
    hashes[Path(__file__).relative_to(ROOT).as_posix()] = digest(Path(__file__))
    for name in ["arithmetic", "filters"]:
        key = "reference_models/fixed_point/" + name + ".py"
        hashes[key] = digest(ROOT / key)
    runs = [verify_file(folder, False), verify_file(folder / "dense", True)]
    return {
        "scope": "Isolated trial top. Verilator digital simulation, common ideal timing. Fixed owner per reset, static pan and scene. No pin timing, hardware, handoff or physical mute evidence.",
        "simulator": (folder / "version").read_text().strip(),
        "rates_Hz": list(RATES),
        "clock_target_Hz": 125000000,
        "pc_positions_zero_based": [0, 2, 5],
        "owner_positions_zero_based": [3, 5, 1, 4, 0, 2, 3, 5, 1],
        "frames_per_run": 76,
        "runs_per_layout": 9,
        "startup_grant_frames": [grant_tick(pc) for pc in (0, 2, 5)],
        "peak_base_mixer_cycles": 616,
        "sum_valid_cycle": 10,
        "pair_valid_cycle": 210,
        "first_pair_frame": 11,
        "first_serial_main_frame": 13,
        "latency_from_strip_launch_frames": 8,
        "startup": "Two initial empty ADC reads on every box. Only the serving gateway has a USB activation, with one empty serial transfer and one empty core read. Counts retained across ownership changes.",
        "layouts": runs,
        "rejected_trace_mutations": corruptions(folder),
        "verilator_warnings": dict(
            sorted(
                Counter(
                    line.split(":")[0].split("-", 1)[1]
                    for line in (folder / "lint.log").read_text().splitlines()
                    if line.startswith("%Warning-")
                ).items()
            )
        ),
        "inputs_sha256": inputs,
        "sources_sha256": hashes,
    }
