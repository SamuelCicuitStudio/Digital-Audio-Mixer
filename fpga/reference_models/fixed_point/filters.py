# SPDX-License-Identifier: MIT
"""Transaction-level integer reference. All sums use unbounded Python integers."""

from math import isqrt

from fixed_point.arithmetic import round_sat, saturate

ONE = 1 << 29


class Fir:
    def __init__(self, size):
        self.history = [0] * size

    def apply(self, x, coeff, bypass=False):
        self.history = [x] + self.history[:-1]
        acc = sum(c * v for c, v in zip(coeff, self.history, strict=True))
        return (x, 0) if bypass else round_sat(acc, 29, 32)


class Biquad:
    def __init__(self, save_error=True):
        self.x1 = self.x2 = self.y1 = self.y2 = self.error = 0
        self.save_error = save_error

    def apply(self, x, coeff, bypass=False):
        b0, b1, b2, neg_a1, neg_a2 = coeff
        acc = (
            b0 * x
            + b1 * self.x1
            + b2 * self.x2
            + neg_a1 * self.y1
            + neg_a2 * self.y2
            + self.error
        )
        wet, clip = round_sat(acc, 29, 32)
        self.error = acc - wet * ONE if self.save_error and not clip else 0
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, wet
        return (x, 0) if bypass else (wet, clip)


class Meter:
    def __init__(self, length):
        self.window = []
        self.length = length

    def push(self, sample):
        self.window.append(sample)
        if len(self.window) < self.length:
            return None
        values, self.window = self.window, []
        return max(map(abs, values)), isqrt(sum(v * v for v in values) // self.length)


class Lane:
    def __init__(self):
        self.fir = Fir(8)
        self.iir = Biquad()
        self.coeff = [ONE] + [0] * 7 + [ONE] + [0] * 4
        self.meter = Meter(64)
        self.gain = self.total = self.tag = 0

    def process(self, x, target, step, bypass, first):
        raw = x * self.gain
        self.total, mac_clip = saturate(raw + (0 if first else self.total), 64)
        self.gain += max(-step, min(target - self.gain, step))
        scaled, gain_clip = (x, 0) if bypass & 1 else round_sat(raw)
        filtered, fir_clip = self.fir.apply(scaled << 4, self.coeff[:8], bypass & 2)
        y, iir_clip = self.iir.apply(filtered, self.coeff[8:], bypass & 4)
        pcm, pcm_clip = round_sat(y, 4, 24)
        meter = self.meter.push(pcm)
        tag = self.tag
        self.tag = (self.tag + 1) & 65535
        return (
            filtered,
            y,
            pcm,
            gain_clip | fir_clip | iir_clip | pcm_clip | mac_clip,
            self.total,
            int(meter is not None),
            tag,
            *(meter or (0, 0)),
        )
