# SPDX-License-Identifier: MIT
"""Challenge startup observations and a correctly encoded, mispatched packet."""

import json
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from roster import Packet, ethernet, review


def challenge_acquisition(folder, units):
    """Corrupt one remote grant at a time while leaving every PCM byte intact."""
    row = review(folder, units)
    reference = json.loads(Path("reports/audit/roster-T.json").read_bytes())
    prior = reference["rows"][units - 2]
    if prior["units"] != units or prior["capture"] != row["capture"]:
        raise ValueError("settled network capture changed since revision T")
    original = folder / str(units)
    log = (original / "run.log").read_text()
    expected = 6 + units  # Leader zero, PC one. Wait for the longest branch.
    event = f"ACQUIRE owner={expected} usb={expected} frames=76\n"
    case = f"ROSTER size={units} rate=48000 leader=0 pc=1 peak=616\n"
    if log.count(event + case) != 1:
        raise ValueError("remote acquisition not identified")
    variants = {
        "early owner": event.replace(f"owner={expected}", "owner=6"),
        "early USB": event.replace(f"usb={expected}", "usb=6"),
        "short observation": event.replace("frames=76", "frames=75"),
        "missing observation": "",
    }
    with TemporaryDirectory() as temp:
        target = Path(temp) / str(units)
        target.mkdir()
        (target / "capture.hex").write_bytes((original / "capture.hex").read_bytes())
        for label, altered in variants.items():
            (target / "run.log").write_text(
                log.replace(event + case, altered + case),
                encoding="ascii",
                newline="\n",
            )
            try:
                review(Path(temp), units)
            except ValueError as err:
                if not altered:
                    if str(err) != "missing startup observations":
                        raise
                elif not isinstance(err.args[0], tuple) or err.args[0][:5] != (
                    "acquisition",
                    units,
                    48000,
                    0,
                    1,
                ):
                    raise
            else:
                raise AssertionError("accepted " + label)
    print(f"PASS {units} boxes rejected {len(variants)} startup changes")


def trial(folder):
    units = 6
    baseline = review(folder, units)
    if baseline["capture_frames"] != 5616:
        raise ValueError("unexpected six-box fixture")
    original = folder / str(units)
    with TemporaryDirectory() as temp:
        target = Path(temp) / str(units)
        target.mkdir()
        (target / "run.log").write_bytes((original / "run.log").read_bytes())
        with (original / "capture.hex").open() as capture:
            raw = bytes.fromhex(capture.readline())
            packet = Packet.read(raw[50:-4])
            # Two ADC channels from opposite ends of a 6-unit line.
            words = list(packet.pcm)
            words[0], words[60] = words[60], words[0]
            swapped = ethernet(replace(packet, pcm=tuple(words)))
            if swapped[74] == raw[74] or ethernet(packet) != raw:
                raise ValueError("invalid swap")
            with (target / "capture.hex").open(
                "w", encoding="ascii", newline="\n"
            ) as out:
                out.write(swapped.hex() + "\n")
                out.write(capture.read())
        try:
            review(Path(temp), units)
        except ValueError as err:
            if not isinstance(err.args[0], tuple) or err.args[0][:6] != (
                6,
                48000,
                0,
                0,
                24,
                74,
            ):
                raise
            print("PASS valid swapped channels rejected at payload byte 74")
        else:
            raise AssertionError("mixed-up capture accepted")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for count in range(2, 7):
        challenge_acquisition(root, count)
    trial(root)
