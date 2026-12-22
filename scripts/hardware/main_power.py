# SPDX-License-Identifier: MIT
"""Illustrative MAIN rail loads. See MAIN-POWER-REVIEW.md for scope and evidence."""

from collections import Counter
from math import pi, sqrt

from audit import SOURCE, read, require, source_map


def inventory(board):
    pads, parts = source_map(board)
    require(parts["U61"]["MPN"] == "THN 15-2421WI", "Review analog source ratings")
    require(parts["U80"]["MPN"] == "THN 15-2425WI", "Review phantom source ratings")
    counts = []
    for net in ("AVP5", "AVN5"):
        loads = {pin.split(".")[0] for pin, rail in pads.items()
                 if rail == net and pin.startswith("U")} - {"U61"}
        counts.append(Counter(parts[ref]["MPN"] for ref in loads))
    require(counts[0] == counts[1], "Analog rails supply different IC sets")
    count = counts[0]
    require(set(count) == {"PGA2500IDBR", "OPA1652AIDR", "OPA1622IDRCR", "TMUX7412FRRPR"},
            "Review analog load assumptions")
    require(count["OPA1652AIDR"] == 28, "Review reconstruction and cue load count")
    mic = count["PGA2500IDBR"]
    require(mic == 12 and count["OPA1622IDRCR"] == mic + 1, "Review FLEX and PHONES count")
    resistors = {c["ref"]: c["value"] for c in board["intent"]["components"] if c["kind"] == "R"}
    for i in range(mic):
        require(resistors[f"R{298 + 7*i}"] == "22K", "Review bleeders")
    for ref, value in {"R290":"36K", "R291":"1K", "R563":"392K", "R564":"10K"}.items():
        require(resistors[ref] == value, "Review voltage thresholds")
    selectors = [ref for ref, part in parts.items() if part["MPN"]=="MAX14778ETP+"]
    require(len(selectors)==mic and all(pads[ref+".13"]=="3V3" for ref in selectors), "TRS supply")
    return count


def model(count, sends, *, rms=1, impedance=32, mic_ma=10):
    """Allocate unused FLEX sockets to microphones. Include fixed stereo PHONES."""
    channels = count["PGA2500IDBR"]
    require(0 <= sends <= channels, "Invalid partition")
    microphones = channels - sends
    earpieces = 2 * (sends + 1)
    # Typical quiescent values in mA. The PGA digital supply returns via AVN5.
    amps = 2 * count["OPA1652AIDR"] * 2 + earpieces * 2.6 + 2 * microphones * .005
    idle_pos = (channels * 30 + amps) / 1000
    idle_neg = (channels * 31 + amps) / 1000
    # Coherent sine waves into resistive loads, ideal class B approximation.
    peak = earpieces * sqrt(2) * rms / impedance
    analog_w = 5 * (idle_pos + idle_neg + 2 * peak / pi)
    ph_reg = 1.24 * (1 + 36)
    p48_ma = microphones * (mic_ma + ph_reg / 22)
    # U80 always starts with the common bus. Its actual light-load efficiency
    # and idle losses have to be measured, even with every PhotoMOS open.
    phantom_w = 48 * (p48_ma + 1.24) / 1000
    return idle_pos + peak, idle_neg + peak, analog_w, p48_ma, phantom_w


if __name__ == "__main__":
    count = inventory(read(SOURCE / "BETTY-MAIN.json"))
    print("Typical partial loads only. Positive and negative peak magnitudes in amperes.")
    print("AUX  P48     +peak     -peak    U61 W   P48 mA    U80 W   Review")
    for n in range(13):
        pos, neg, audio, current, phantom = model(count, n)
        flag = "peak > 1.5 A" if max(pos, neg) > 1.5 else ""
        print(f"{n:3} {12-n:4} {pos:9.3f} {neg:9.3f} {audio:8.2f} {current:8.2f} {phantom:8.2f}   {flag}")
    print("Ideal high regulator / low rising trip (V)", round(1.28 * 37, 3), round(1.17 * 40.2, 3))
    print("U61 screen excludes switches, line loads, other rails, losses and thermal margin.")
    # Separate low-voltage switch allocation. R_ON is for E grade and the
    # 2R2 series part is nominal. PHONES does not use this selector.
    amps = count["PGA2500IDBR"] * .010
    resistance = 2.2 + 1.5
    gain = 32 / (32 + resistance)
    print(f"TRS selectors at 3.3 V: {amps*1000:.0f} mA, {3.3*amps:.3f} W")
    print(f"32 ohm example: {1/gain:.3f} V driver per volt at load, {1000*gain**2/32:.1f} mW at 1 V drive")
