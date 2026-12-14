# SPDX-License-Identifier: MIT
"""Optional control-side certificate for static bell magnitude error.

Compare Q3.29 rows to the unnormalized binary64 design. Evaluate exact
integer inequalities over x=sin²(pi*f/fs), 0..1. A precision screen cannot
certify headroom, history changes, arithmetic noise or an analog response.
"""

import itertools
from dataclasses import dataclass
from fractions import Fraction
from math import asin, comb, cos, lcm, pi, sin, sqrt

from floating_point.mono import SCALE, Bell

# An illustrative engineering screen slightly tighter than 0.05 dB.
SCREEN = Fraction(101157945, 100000000)


@dataclass(frozen=True)
class Result:
    status: str
    witness: Fraction | None
    nodes: int

    def frequency(self, rate):
        if self.witness is None:
            return None
        return rate * asin(sqrt(float(self.witness))) / pi


def _squared(a, b, c):
    """Binomial-weighted degree-2 Bernstein coefficients of squared modulus."""
    # Rotate by one sample. Real = b+(a+c)*(1-2x), imag² = 4(a-c)² x(1-x).
    return [
        (a + b + c) ** 2,
        2 * (b * b - (a + c) ** 2 + 2 * (a - c) ** 2),
        (b - a - c) ** 2,
    ]


def _product(left, right):
    out = [0] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            out[i + j] += a * b
    return out


def _polynomials(rate, point):
    if not isinstance(point, Bell):
        raise TypeError("expected a bell point")
    b0, b1, b2, f, g = map(int, point.row(rate))
    if not (-SCALE < g < SCALE and abs(f) < SCALE - g):
        raise ValueError("unstable quantized pole")
    w = 2 * pi * point.hz / rate
    alpha = sin(w) / (2 * point.q)
    amp = 10 ** (point.db / 40)
    mid = -2 * cos(w)
    # A common scale preserves the exact binary64 row without floating
    # cancellation in the response polynomial.
    factors = [
        1 + alpha * amp,
        mid,
        1 - alpha * amp,
        1 + alpha / amp,
        mid,
        1 - alpha / amp,
    ]
    words = [float(x).as_integer_ratio() for x in factors]
    scale = max(d for _, d in words)
    a, b, c, d, e, h = [n * (scale // den) for n, den in words]
    if not (a > abs(c) and abs(b) < a + c and d > abs(h) and abs(e) < d + h):
        raise ValueError("reference singularity")
    return (
        _product(_squared(b0, b1, b2), _squared(d, e, h)),
        _product(_squared(SCALE, -f, -g), _squared(a, b, c)),
    )


def _split(poly):
    """Half-interval de Casteljau, scaled by the same positive 2**degree."""
    left, right = [], []
    while poly:
        left.append(poly[0] << (len(poly) - 1))
        right.append(poly[-1] << (len(poly) - 1))
        poly = [a + b for a, b in itertools.pairwise(poly)]
    return left, right[::-1]


def _sign(poly, budget):
    stack = [(poly, 0, 0)]
    nodes = 0
    while stack and nodes < budget:
        row, i, depth = stack.pop()
        nodes += 1
        if row[0] < 0 or row[-1] < 0:
            return Result("outside", Fraction(i + (row[0] >= 0), 2**depth), nodes)
        if min(row) < 0:
            # A negative interior coefficient alone is inconclusive.
            if depth == 64:
                return Result("unresolved", None, nodes)
            lo, hi = _split(row)
            stack.extend(((hi, 2 * i + 1, depth + 1), (lo, 2 * i, depth + 1)))
    return Result("unresolved" if stack else "within", None, nodes)


def screen(rate, points, limit=SCREEN, *, budget=8192):
    """Bound both power ratios. Only 'within' certifies the supplied rows."""
    if rate not in (48000, 96000, 192000) or len(points) > 8:
        raise ValueError("unsupported profile")
    if (
        not isinstance(limit, Fraction)
        or limit <= 1
        or type(budget) is not int
        or budget < 1
    ):
        raise ValueError("invalid limit or subdivision budget")
    num = den = [1]
    for point in points:
        if point is None:
            continue
        a, b = _polynomials(rate, point)
        num = _product(num, a)
        den = _product(den, b)
    # Divide out the binomial weights using a common integer multiplier.
    weights = [comb(len(num) - 1, i) for i in range(len(num))]
    scale = lcm(*weights)
    nodes = 0
    for left, right in [(num, den), (den, num)]:
        row = [
            (limit.numerator * a - limit.denominator * b) * (scale // w)
            for a, b, w in zip(left, right, weights, strict=True)
        ]
        result = _sign(row, budget - nodes)
        nodes += result.nodes
        if result.status != "within":
            return Result(result.status, result.witness, nodes)
    return Result("within", None, nodes)
