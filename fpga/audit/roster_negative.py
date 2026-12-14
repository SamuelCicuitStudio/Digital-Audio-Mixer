# SPDX-License-Identifier: MIT
"""Challenge the full-line checker with a valid but incorrectly patched frame."""

import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from roster import Packet, ethernet, review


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
    trial(Path(sys.argv[1]))
