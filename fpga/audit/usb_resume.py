# SPDX-License-Identifier: MIT
"""Decode one FPGA's serial recording and DAC bits across live controller loss."""

import argparse
import hashlib
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

RATES = (48000, 96000)
PATCHES = (6, 8)
TICKS = range(9, 68)
# First tick of an interruption and first tick with service restored.
EVENTS = ((14, 20), (32, 38), (50, 56))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(frame, channel, player=False):
    # Signed, channel- and time-specific values. ADC and computer never alias.
    amplitude = 90001 + 1031 * frame + 7951 * channel + 1200000 * player
    return -amplitude if (channel + frame + player) % 2 else amplitude


def output_word(inputs, frame, channel, record):
    """Reference patch on the external wires, with three frames of latency."""
    t = frame - 3
    if record:
        if channel >= inputs or any(begin <= frame < end + 4 for begin, end in EVENTS):
            return 0
        return source(t, channel)
    if channel < inputs or channel >= 14:
        return 0
    # Audio sampled on the tick two periods before this output frame.
    # On the unannounced clock loss there is one more complete source word.
    with_usb = not any(
        begin + 2 + (begin == 50) <= frame < end + 4 for begin, end in EVENTS
    )
    local = [source(t, k) for k in range(inputs)]
    if channel >= 12:
        side = channel - 12
        total = sum(local) + sum(local[side::2])
        if inputs == 8 and with_usb:
            total += 2 * source(t, 10 + side, True)
    else:
        aux = channel - inputs
        total = sum(local) + 5 * local[aux]
        if with_usb:
            total += 2 * source(t, aux, True)
    return round(Fraction(total, 16))


def serial(inputs, tick, lane, record):
    """Tick is eight serial edges into slot zero. Include the next high byte."""

    def packed(frame):
        return b"".join(
            (output_word(inputs, frame, ch, record) & 0xFFFFFF).to_bytes(3, "big")
            + b"\0"
            for ch in range(8 * lane, 8 * lane + 8)
        )

    # The first byte is already shifted before the disconnect. Both capture
    # lines go low at detach. The monitor records zero when BCLK is absent.
    if record and any(begin <= tick < end for begin, end in EVENTS):
        return bytes(32)
    current, following = packed(tick), packed(tick + 1)
    if record and tick + 1 in (14, 32, 50):
        following = packed_before_loss(inputs, tick + 1, lane)
    return current[1:] + following[:1]


def packed_before_loss(inputs, frame, lane):
    ch = 8 * lane
    return bytes([(source(frame - 3, ch) >> 16) & 255 if ch < inputs else 0])


def expected_state(tick):
    attached = not (14 <= tick < 20 or 32 <= tick < 38)
    clock = not (32 <= tick < 38 or 50 <= tick < 56)
    valid = not (14 <= tick < 22 or 32 <= tick < 40 or 51 <= tick < 58)
    return (
        int(attached),
        256 * int(clock),
        int(attached),
        int(valid),
        int(tick in (53, 56)),
    )


def recovery(records, inputs):
    """Reassemble complete capture frames from the two tick fragments.

    The simulated reattachment cuts slot zero after eight bits. Check
    that the FPGA itself transmits silence until the first fully new
    input frame. The controller has no filter in this test.
    """
    windows = []
    for _, resume in EVENTS:
        first = None
        published = []
        for frame in range(resume + 1, resume + 7):
            samples = []
            for offset in (32, 0):
                previous = records[frame - 1][offset : offset + 32]
                current = records[frame][offset : offset + 32]
                stream = previous[-1:] + current[:31]
                for j in range(0, 32, 4):
                    samples.append(
                        int.from_bytes(stream[j : j + 3], "big", signed=True)
                    )
            if any(samples) and first is None:
                first = frame
            # Tag against a library of ADC samples, independent of which
            # frame the recorder would like to publish. Tags never repeat.
            matches = [
                k
                for k in range(68)
                if samples == [source(k, i) if i < inputs else 0 for i in range(16)]
            ]
            if frame < resume + 4:
                if any(samples):
                    raise ValueError("capture resumed before priming")
            elif matches != [frame - 3]:
                raise ValueError(("recording source", resume, frame, matches))
            if frame >= resume + 4:
                if len(matches) != 1 or matches[0] <= resume:
                    raise ValueError("recording crosses activation")
                published.append(matches[0])
        if first != resume + 4 or published != [resume + 1, resume + 2, resume + 3]:
            raise ValueError("capture qualification")
        windows.append(
            {
                "resume_tick": resume,
                "first_nonzero_capture_frame": first,
                "first_capture_input_frame": first - 3,
                "silent_complete_frames": 3,
                "verified_input_frames_after_guard": published,
            }
        )
    return windows


def compare(path):
    lines = path.read_text().splitlines()
    expected = [(r, i, t) for r in RATES for i in PATCHES for t in TICKS]
    if len(lines) != len(expected):
        raise ValueError(("trace length", len(lines)))
    rows = []
    for line, (rate, inputs, tick) in zip(lines, expected, strict=True):
        fields = line.split()
        if len(fields) != 12 or tuple(map(int, fields[:3])) != (rate, inputs, tick):
            raise ValueError(("case order", rate, inputs, tick))
        state = tuple(map(int, fields[3:8]))
        if state != expected_state(tick):
            raise ValueError(("state", rate, inputs, tick, state, expected_state(tick)))
        # Two startup reads, then one empty outgoing word and one
        # empty core read per announced reconnect. With no detach flag
        # the clock timeout accounts for seven consecutive empty reads.
        empty = 2 + (tick >= 21) + (tick >= 39) + min(7, max(0, tick - 50))
        tx_empty = (tick >= 20) + (tick >= 38) + (tick >= 56)
        if int(fields[9], 16) != (tx_empty << 64) | empty:
            raise ValueError(("counts", rate, inputs, tick, fields[9]))
        if tick == TICKS.start:
            records = {}
            counts = Counter()
            peak = 0
            initial = fields[9]
        if int(fields[8]) != {6: 406, 8: 408}[inputs]:
            raise ValueError(("peak", rate, inputs, tick, fields[8]))
        peak = max(peak, int(fields[8]))
        counts["discards"] += state[-1]
        counts["capture_bits"] += 2 * state[1]
        counts["dac_bits"] += 512
        for record, text in zip((True, False), fields[10:], strict=True):
            actual = bytes.fromhex(text)
            want = serial(inputs, tick, 1, record) + serial(inputs, tick, 0, record)
            if actual != want:
                idx = next(
                    (i for i, (a, b) in enumerate(zip(actual, want)) if a != b), -1
                )
                raise ValueError(
                    (
                        "capture" if record else "DAC",
                        rate,
                        inputs,
                        tick,
                        idx,
                        actual.hex(),
                        want.hex(),
                    )
                )
        records[tick] = bytes.fromhex(fields[10])
        if tick == TICKS.stop - 1:
            rows.append(
                dict(
                    rate=rate,
                    inputs=inputs,
                    aux=12 - inputs,
                    frames=len(TICKS),
                    capture_recovery=recovery(records, inputs),
                    peak_cycles=peak,
                    first_counts=initial,
                    last_counts=fields[9],
                    **counts,
                )
            )
    return rows


def negative(trace):
    """Require one wrong bit, wrong ordering, or a stale word to be detected."""
    from tempfile import TemporaryDirectory

    lines = trace.read_text().splitlines()
    # Mutate readbacks at the first capture and playback frames after reconnect.
    # The monitor logs both lanes high lane first. Each tick straddles two frames.
    trials = []
    for tick, column, offset, label in (
        (18, 11, 55, "local_aux_during_loss"),
        (20, 10, 34, "premature_capture"),
        (22, 10, 34, "old_capture_window"),
        (23, 10, 34, "straddling_capture_window"),
        (24, 10, 34, "first_fresh_capture"),
        (24, 11, 55, "first_live_return"),
        (39, 11, 55, "early_return_after_clock_restart"),
        (51, 7, None, "missed_clock_diagnostic"),
        (57, 6, None, "early_playback_valid"),
        (58, 9, None, "queue_error_counter"),
        (60, 11, 55, "first_return_after_clock_loss"),
        (65, 11, 58, "nonzero_padding"),
    ):
        updated = lines.copy()
        idx = tick - TICKS.start
        fields = updated[idx].split()
        if offset is None:
            if column == 9:
                fields[column] = f"{int(fields[column], 16) ^ 1:040x}"
            else:
                fields[column] = str(int(fields[column]) ^ 1)
        else:
            wire = bytearray.fromhex(fields[column])
            wire[offset] ^= 1
            fields[column] = wire.hex()
        updated[idx] = " ".join(fields)
        trials.append((label, updated, tick))
    # Simulate a queue replaying an entire pre-disconnect serial interval.
    for column, label, tick in ((10, "stale_capture", 22), (11, "stale_converter", 24)):
        updated = lines.copy()
        idx = tick - TICKS.start
        fields = updated[idx].split()
        fields[column] = lines[11 - TICKS.start].split()[column]
        updated[idx] = " ".join(fields)
        trials.append((label, updated, tick))
    with TemporaryDirectory() as tmp:
        altered = Path(tmp) / "wires.log"
        for label, updated, tick in trials:
            altered.write_text("\n".join(updated) + "\n", encoding="ascii")
            try:
                compare(altered)
            except ValueError as exc:
                if not isinstance(exc.args[0], tuple) or exc.args[0][1:4] != (
                    48000,
                    6,
                    tick,
                ):
                    raise
            else:
                raise ValueError("accepted " + label)
    return [label for label, _, _ in trials]


def report(folder):
    files = {
        "audit/usb_resume.v",
        "audit/usb_resume.sh",
        "simulation/system.f",
        "build/vectors/system.cfg",
        *(
            p
            for p in Path("simulation/system.f").read_text().splitlines()
            if p.startswith("rtl/")
        ),
    }
    hashes = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    if set(hashes) != files or any(digest(Path(p)) != h for p, h in hashes.items()):
        raise ValueError("input mismatch")
    engines = {}
    trace = None
    for engine, name in (("iv", "Icarus"), ("vl", "Verilator")):
        root = folder / engine
        version = (root / "version").read_text().splitlines()[0]
        log = (root / "run.log").read_text().splitlines()
        expected = [
            f"RESUME rate={rate} inputs={n} frames=59"
            for rate in RATES
            for n in PATCHES
        ] + ["PASS usb_resume cases=4 interruptions=12 frames=236"]
        if (
            name not in version
            or any("FAIL" in s or "Error" in s for s in log)
            or [s for s in log if s.startswith(("RESUME ", "PASS "))] != expected
            or digest(root / "system.cfg") != hashes["build/vectors/system.cfg"]
        ):
            raise ValueError(engine)
        wire = root / "wires.log"
        rows = compare(wire)
        if trace and wire.read_bytes() != trace.read_bytes():
            raise ValueError("simulators disagree")
        trace = wire
        engines[name] = version
    return {
        "scope": "One unmodified betty_system. Local PCM at the external controller and converter TDM pins. Ideal phase-locked clocks with pauses. No USB packets, host driver, analog I/O or physical timing.",
        "capture_guard": "RTL suppresses capture until the synchronized converter backlog and the partial frame have passed. Check the unfiltered pins. At this clock phase the fourth complete frame after restart is the first fresh one.",
        "engines": engines,
        "events_per_case": [
            "Disconnected at tick 14, reconnect 20, serial clock running",
            "Detached with stopped bit clock at 32, reconnect and resume 38",
            "Clock alone stops at 50, resumes 56 with attach held high",
        ],
        "tick_phase": "8 bits into each 256-edge TDM frame. Check from tick 9 through 67 inclusive. Low byte is padding.",
        "queue_counts": "Hex high to low, 32 bits each. Framing, serial RX overflow, serial TX empty, core TX overflow, core RX empty.",
        "cases": rows,
        "totals": {
            k: sum(r[k] for r in rows)
            for k in ("frames", "capture_bits", "dac_bits", "discards")
        },
        "rejected_trace_mutations": negative(trace),
        "trace_sha256": digest(trace),
        "inputs_sha256": {
            **hashes,
            "audit/usb_resume.py": digest(Path("audit/usb_resume.py")),
        },
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data = report(args.folder)
    args.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(
        "PASS", data["totals"], len(data["rejected_trace_mutations"]), "negative checks"
    )
