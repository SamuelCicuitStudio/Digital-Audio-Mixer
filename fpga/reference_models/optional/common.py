# SPDX-License-Identifier: MIT
"""Units and common checks for the optional-processing experiments."""

import math

import numpy as np

SEED = 0xB389
RATES = (48000, 96000, 192000)


def rms(x):
    return math.sqrt(np.mean(np.asarray(x, dtype=float) ** 2))


def db(x):
    return 20 * math.log10(max(1e-15, abs(x)))


def snr(clean, actual):
    return db(rms(clean) / max(rms(actual - clean), 1e-15))


def record(
    name,
    rate,
    samples,
    multiplies,
    words,
    traffic,
    metrics,
    checks,
    *,
    hop=1,
    control=0,
):
    """Costs are a dataflow ledger for one job. Samples and words can include banks."""
    if not all(math.isfinite(v) for v in metrics.values()) or not all(checks.values()):
        raise ValueError((name, rate, metrics, checks))
    return {
        "name": name,
        "rate_hz": rate,
        "latency_samples": samples,
        "latency_ms": round(samples * 1000 / rate, 6),
        "hop_samples": hop,
        "real_products_per_job": int(multiplies),
        "state_words": int(words),
        "read_write_words_per_job": int(traffic),
        "extra_control_slots_per_job": int(control),
        "products_per_second": math.ceil(multiplies * rate / hop),
        "history_bytes_per_second": math.ceil(traffic * 4 * rate / hop),
        "metrics": {key: round(float(value), 9) for key, value in metrics.items()},
        "checks": list(checks),
    }
