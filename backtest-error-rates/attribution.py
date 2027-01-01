"""Matched three-year training and reserve segments. Run to stdout."""

import csv
import sys
import numpy as np
from scipy.stats import t
from experiment import YEAR, noise, wilson


def panel(x, k):
    drift = (np.arange(100) < k) / YEAR
    train = x[:, :, :156] + drift[None, :, None]
    raw = YEAR * train.mean(2) / train.std(2, ddof=1)
    winner = raw.argmax(1)
    rows = np.arange(len(x))
    reserve = x[:, :, 156:]
    mult = YEAR / reserve.std(2, ddof=1)
    d = (reserve.mean(2) * mult)[rows, winner]
    p = d + drift[winner] * mult[rows, winner]
    c = 0.02 * mult[rows, winner]
    fixed = raw[:, 0] - (reserve[:, 0].mean(1) + drift[0]) * mult[:, 0]
    return np.stack([raw[rows, winner], p, p - c, d, d - c, fixed, winner < k])


def summarize(data):
    train, p, pc, d, dc, fixed, active = data
    n = len(p)
    cutoff = t.isf(0.05, 155) / np.sqrt(3)
    for name, values in zip(
        ("train", "persistent", "persistent_net", "decay", "decay_net"), data[:5]
    ):
        passed = values > cutoff
        for event, mask in [
            ("pass", passed),
            ("hit", passed & (active == 1) & (not name.startswith("decay"))),
        ]:
            yield name, event, *wilson(mask.sum(), n)

    def mean(name, x):
        center = x.mean()
        half = t.isf(0.025, n - 1) * x.std(ddof=1) / np.sqrt(n)
        return name, "SR", center, center - half, center + half

    for name, x in zip(
        ("train", "persistent", "persistent_net", "decay", "decay_net", "fixed_gap"),
        data,
    ):
        yield mean(name, x)
    components = {"selection": train - p, "fee": d - dc, "regime": p - d}
    for name, x in components.items():
        yield mean(name, x)
    for label, total in [("stable", train - pc), ("lost", train - dc)]:
        yield mean(label, total)
        for name, x in components.items():
            if label == "stable" and name == "regime":
                continue
            ratio = x.mean() / total.mean()
            residual = (x - ratio * total) / total.mean()
            half = t.isf(0.025, n - 1) * residual.std(ddof=1) / np.sqrt(n)
            yield label + "_" + name, "share", ratio, ratio - half, ratio + half


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("k contrast metric estimate low high".split())
    samples = {k: [] for k in (0, 1, 5, 100)}
    for j in range(64):
        x = noise(np.random.default_rng([74001, j]), 0, 64, 100, 312)
        for k in samples:
            samples[k].append(panel(x, k))
    for k, parts in samples.items():
        for row in summarize(np.hstack(parts)):
            writer.writerow([k, *row])
