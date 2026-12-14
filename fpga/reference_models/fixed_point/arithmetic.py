# SPDX-License-Identifier: MIT
"""Integer oracle. Samples stay in signed PCM codes throughout."""


def saturate(value, bits):
    limit = 1 << (bits - 1)
    result = max(-limit, min(limit - 1, value))
    return result, int(value != result)


def round_sat(value, drop=15, bits=24):
    q, r = divmod(value, 1 << drop)
    half = 1 << (drop - 1)
    return saturate(q + int(r > half or (r == half and q % 2)), bits)


class Arithmetic:
    """Model post-edge ramp, gain and raw dot product. Reset flushes the pipeline."""

    def __init__(self):
        self.gain = self.sample = self.total = 0
        self.pending = None

    def cycle(self, reset, valid, first, bypass, sample, target, step):
        if reset:
            self.__init__()
        ready, clip, overflow = 0, 0, 0
        if self.pending is not None:
            x, k, start, dry = self.pending
            product = x * k
            ready = 1
            self.sample, clip = (x, 0) if dry else round_sat(product)
            self.total, overflow = saturate((0 if start else self.total) + product, 48)
        self.pending = None
        if valid and not reset:
            self.pending = sample, self.gain, first, bypass
            self.gain += max(-step, min(target - self.gain, step))
        return self.gain, ready, self.sample, clip, self.total, overflow
