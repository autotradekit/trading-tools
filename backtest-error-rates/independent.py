"""Separate direct simulation with time-major panels and signals at the end."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t


def score(x):
    n = x.shape[1]
    s = x.sum(axis=1)
    ss = np.einsum("btj,btj->bj", x, x)
    return s * np.sqrt((n - 1) / (n * ss - s**2))


def trial(x, k, cutoff):
    train = score(x[:, :156])
    selected = train.argmax(1)
    hold = score(x[:, 156:])[np.arange(len(x)), selected]
    whole = score(x)
    best = whole.argmax(1)
    maximum = whole.max(1)
    result = {}
    for method, rule, test, bound in [
        ("sim", best, maximum, cutoff),
        ("split", selected, hold, t.ppf(0.95, 155)),
        ("bonf", best, maximum, t.ppf(0.9995, 311)),
    ]:
        active = rule >= 100 - k
        passed = test > bound
        for event, mask in zip(
            ("hit", "false", "reject"), (passed & active, passed & ~active, ~passed)
        ):
            result[k, method, event] = int(mask.sum())
    return result


def run(out):
    with (out / "cutoff.csv").open() as f:
        cutoff = float(next(csv.DictReader(f))["cutoff"])
    with (out / "comparison.csv").open() as f:
        rows = list(csv.DictReader(f))
    rng = np.random.Generator(np.random.PCG64(86001))
    totals = {}
    for _ in range(512):
        z = rng.standard_normal((64, 312, 101))
        x = (z[:, :, :100] + z[:, :, 100:]) / np.sqrt(2)
        previous = 0
        for k in (0, 1, 5, 100):
            x[:, :, 100 - k : 100 - previous] += 1 / np.sqrt(52)
            previous = k
            for key, count in trial(x, k, cutoff).items():
                totals[key] = totals.get(key, 0) + count
    with (out / "independent.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("k method outcome count n rate main_count difference".split())
        for r in rows:
            key = int(r["k"]), r["method"], r["outcome"]
            if key not in totals:
                continue
            n = 32768
            base = int(r["count"])
            count = totals.pop(key)
            w.writerow([*key, count, n, count / n, base, (count - base) / n])
    assert not totals


if __name__ == "__main__":
    run(Path(sys.argv[1]))
