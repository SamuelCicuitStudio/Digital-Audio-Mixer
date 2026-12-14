# SPDX-License-Identifier: MIT
"""Independent mono and legacy stereo reference for betty_strip."""

from fixed_point.arithmetic import round_sat
from fixed_point.filters import Biquad, Meter


def lookup(table, level):
    if not level:
        return table[0]
    exponent = level.bit_length() - 1
    fraction = (level << 11) >> exponent
    base = 1 + 8 * exponent + ((fraction >> 8) & 7)
    return table[base] + ((table[base + 1] - table[base]) * (fraction & 255) // 256)


class Strip:
    def __init__(self, words):
        self.words = words
        if len(words) not in (560, 585):
            raise ValueError("Unexpected profile length")
        self.base = len(words) - 525
        self.n = self.base // 5
        self.previous = [[0] * self.n for _ in range(2)]
        self.sections = [[Biquad() for _ in range(self.n)] for _ in range(2)]
        self.level = Meter(32)
        self.rms = self.wait = self.count = 0
        self.open = False
        self.auto = self.smooth = 32768

    def apply(self, left, right, key=0, mix=32, fade=32):
        (
            flags,
            high,
            low,
            wait,
            slopes,
            noise,
            target,
            step,
            maximum,
            ceiling,
            hold,
            trim,
            _,
        ) = self.words[self.base : self.base + 13]
        if trim >= 131072:
            trim -= 262144
        dry = [left, 0 if self.n == 12 else right]
        wet = []
        band = []
        clip = False
        for sample, chain, history in zip(
            dry, self.sections, self.previous, strict=True
        ):
            x = round_sat(sample * trim, 11, 32)[0]
            for i, section in enumerate(chain):
                last = section.error
                if i < (10 if self.n == 12 else 4):
                    section.error = 2 * last - history[i]
                x, c = section.apply(x, self.words[i * 5 : i * 5 + 5])
                history[i] = 0 if c else last
                clip |= bool(c)
                if i == self.n - 2:
                    wet.append(x)
            band.append(abs(x))
        peak = max(map(abs, wet))
        main = abs(key) if flags & 1 else min(8388607, peak >> 4)
        side = min(8388607, max(band) >> 4)
        level = self.rms if flags & 2 else main
        if not flags & 4 or level >= high:
            self.open = True
            self.wait = wait
        elif level < low:
            if self.wait:
                self.wait -= 1
            else:
                self.open = False
        source = main if flags & 16 else self.rms
        if flags & 8 and source > noise:
            estimated = source * self.auto // 32768
            if estimated < target:
                self.auto = min(maximum, self.auto + step)
            elif estimated > target:
                self.auto = max(8192, self.auto - step)
        read = self.level.push(min(8388607, main))
        if read:
            self.rms = read[1]
        goal = (
            lookup(self.words[-512:-256], level)
            * lookup(self.words[-256:], side)
            // 32768
            if self.open
            else 0
        )
        if goal < self.smooth:
            self.smooth = max(goal, self.smooth - (slopes & 65535))
            self.count = hold
        elif self.count:
            self.count -= 1
        else:
            self.smooth = min(goal, self.smooth + (slopes >> 16))
        gain = self.smooth * self.auto // 32768
        if peak:
            gain = min(gain, (ceiling << 19) // peak)
        result = []
        for x, d in zip(wet, dry, strict=True):
            y, c = round_sat(x * gain, 19, 24)
            clip |= bool(c and mix)
            result.append(round_sat((d * (32 - mix) + y * mix) * fade, 10, 24)[0])
        return (*result, gain, int(clip), *wet)
