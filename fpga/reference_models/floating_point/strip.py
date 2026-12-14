# SPDX-License-Identifier: MIT
"""Channel presets. All controls use signed PCM codes, samples or Q15 gain codes."""

import math
from dataclasses import dataclass

import numpy as np
from floating_point.design import SCALE, design, section


def equalizer(kind, rate, frequency, q=0.70710678, db=0):
    if not (0 < frequency < rate / 2 and q > 0):
        raise ValueError("Invalid EQ frequency or Q")
    w = 2 * math.pi * frequency / rate
    c = math.cos(w)
    s = math.sin(w)
    alpha = s / (2 * q)
    amp = 10 ** (db / 40)
    if kind in ("lowpass", "highpass"):
        return design(rate, frequency, kind)[0]
    if kind == "dc":
        pole = math.exp(-w)
        a = [1, -pole, 0]
        b = [(1 + pole) / 2, -(1 + pole) / 2, 0]
    elif kind == "peaking":
        a = [1 + alpha / amp, -2 * c, 1 - alpha / amp]
        b = [1 + alpha * amp, -2 * c, 1 - alpha * amp]
    elif kind in ("lowshelf", "highshelf"):
        sign = 1 if kind == "lowshelf" else -1
        u, v = amp + 1, amp - 1
        d = 2 * math.sqrt(amp) * alpha
        a = [u + sign * v * c + d, -2 * sign * (v + sign * u * c), u + sign * v * c - d]
        b = [
            amp * (u - sign * v * c + d),
            2 * sign * amp * (v - sign * u * c),
            amp * (u - sign * v * c - d),
        ]
    elif kind in ("notch", "bandpass", "allpass"):
        a = [1 + alpha, -2 * c, 1 - alpha]
        b = {
            "notch": [1, -2 * c, 1],
            "bandpass": [alpha, 0, -alpha],
            "allpass": [1 - alpha, -2 * c, 1 + alpha],
        }[kind]
    else:
        raise ValueError(kind)
    return section(b, a)[0]


def channel_eq(rate):
    return [
        equalizer(kind, rate, hz, q, db)
        for kind, hz, q, db in (
            ("dc", 10, 1, 0),
            ("highpass", 65, 0.707, 0),
            ("lowshelf", 150, 0.707, 2),
            ("peaking", 1400, 1.2, -3),
            ("highshelf", 9000, 0.707, 1),
            ("lowpass", 18000, 0.707, 0),
            ("bandpass", 6500, 1.4, 0),
        )
    ]


def positive_knee(distance, width):
    if width == 0 or distance >= width / 2:
        return max(distance, 0)
    if distance <= -width / 2:
        return 0
    return (distance + width / 2) ** 2 / (2 * width)


@dataclass(frozen=True)
class Curve:
    threshold: float = 0
    ratio: float = 1
    knee: float = 0
    expansion_threshold: float = -90
    expansion_ratio: float = 1

    def gain(self, level):
        if min(self.ratio, self.expansion_ratio) < 1 or self.knee < 0:
            raise ValueError("Invalid ratio or knee")
        db = 20 * math.log10(max(level, 1e-9) / 8388608)
        reduction = (1 - 1 / self.ratio) * positive_knee(db - self.threshold, self.knee)
        reduction += (self.expansion_ratio - 1) * positive_knee(
            self.expansion_threshold - db, self.knee
        )
        return 10 ** (-reduction / 20)

    def words(self):
        levels = [0] + [2 ** (i // 8) * (1 + (i % 8) / 8) for i in range(255)]
        return [round(32768 * self.gain(x)) for x in levels]


@dataclass(frozen=True)
class Controls:
    external: bool = False
    rms: bool = False
    gate: bool = False
    auto: str = "off"
    gate_open: int = 32768
    gate_close: int = 16384
    gate_hold: int = 32
    attack: int = 2048
    release: int = 256
    noise: int = 2048
    target: int = 1048576
    step: int = 32
    maximum: int = 65536
    ceiling: int = 8388607
    hold: int = 0
    trim: int = 32768

    def words(self):
        if self.auto not in ("off", "agc", "alc"):
            raise ValueError("Select off, agc or alc")
        flags = (
            int(self.external)
            + 2 * self.rms
            + 4 * self.gate
            + 8 * (self.auto != "off")
            + 16 * (self.auto == "alc")
        )
        fields = [
            self.gate_close,
            self.gate_open,
            self.noise,
            self.target,
            self.ceiling,
        ]
        if (
            min(fields) < 0
            or max(fields) > 8388607
            or self.gate_close > self.gate_open
            or not self.ceiling
        ):
            raise ValueError("Invalid threshold")
        if not 32768 <= self.maximum <= 131071 or not -131072 <= self.trim <= 131071:
            raise ValueError("Invalid gain")
        durations = [self.attack, self.release, self.gate_hold, self.hold, self.step]
        if (
            min(durations) < 0
            or max(durations) > 65535
            or not self.attack
            or not self.release
        ):
            raise ValueError("Invalid duration or step")
        return [
            flags,
            self.gate_open,
            self.gate_close,
            self.gate_hold,
            self.attack + self.release * 65536,
            self.noise,
            self.target,
            self.step,
            self.maximum,
            self.ceiling,
            self.hold,
            self.trim & 0x3FFFF,
            0,
        ]


def preset(sections=None, controls=None, dynamics=None, deess=None, *, count=7):
    controls = controls or Controls()
    dynamics = dynamics or Curve()
    deess = deess or Curve()
    if sections is None:
        sections = [[SCALE, 0, 0, 0, 0]] * count
    if count not in (7, 12) or len(sections) != count:
        raise ValueError("Expected 7 legacy or 12 mono sections")
    for row in sections:
        if len(row) != 5 or min(row) < -(2**31) or max(row) >= 2**31:
            raise ValueError("Invalid coefficients")
        if abs(row[4]) >= SCALE or SCALE - row[4] <= abs(row[3]):
            raise ValueError("Unstable section")
    return (
        list(np.asarray(sections, dtype=int).ravel().tolist())
        + controls.words()
        + dynamics.words()
        + deess.words()
    )
