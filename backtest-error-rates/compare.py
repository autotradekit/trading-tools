"""Replay the six-year panels, with a frozen cutoff and descriptive alternatives."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t

from attribution import panel, summarize
from experiment import YEAR, moments, paired, save, wilson
from study import EVENTS, N, panels

CASES = (0, 1, 5, 100)
HALF = t.isf(0.05, 155)
BONF = t.isf(0.0005, 311)


def replay():
    samples = {k: [] for k in CASES}
    for x in panels(0, 312):
        mean, sd = moments(x)
        for k in CASES:
            scores = (mean + (np.arange(100) < k) / YEAR) * np.sqrt(312) / sd
            samples[k].append(
                np.vstack([panel(x, k), scores.max(1), scores.argmax(1) < k])
            )
    return {k: np.hstack(parts) for k, parts in samples.items()}


def outcomes(passed, active):
    return (passed & active, passed & ~active, ~passed)


def compare(out):
    with (out / "cutoff.csv").open() as f:
        row = next(csv.DictReader(f))
    samples = replay()
    null = samples[0]
    target = (null[1] * np.sqrt(3) > HALF).sum()
    matching = np.sort(null[7])[N - target - 1]
    assert (null[7] > matching).sum() == target
    cuts = {
        "sim": float(row["cutoff"]),
        "lower": float(row["low"]),
        "upper": float(row["high"]),
        "matched": matching,
        "bonf": BONF,
    }
    rates, pairs, means, attr, diag = [], [], [], [], []
    for k, sample in samples.items():
        train, reserve, *_, active, best, real = sample
        a, b = train * np.sqrt(3) > HALF, reserve * np.sqrt(3) > HALF
        selected = active.astype(bool)
        decisions = {"split": outcomes(b, selected)}
        for name, cutoff in cuts.items():
            decisions[name] = outcomes(best > cutoff, real.astype(bool))
        for name, masks in decisions.items():
            for event, mask in zip(EVENTS, masks):
                ci = (
                    wilson(mask.sum(), N)
                    if name != "matched"
                    else (mask.mean(), "", "")
                )
                rates.append([k, name, cuts.get(name, HALF), event, mask.sum(), N, *ci])
        for left, right in [("sim", "split"), ("sim", "bonf"), ("split", "bonf")]:
            for event, x, y in zip(EVENTS, decisions[left], decisions[right]):
                p, q = (x & ~y).sum(), (y & ~x).sum()
                pairs.append([k, left, right, event, p, q, N, *paired(p, q, N)])
        attr.extend([k, *r] for r in summarize(sample[:7]))
        for label in np.unique(selected):
            for half, values in [("train", train), ("test", reserve)]:
                v = values[selected == label]
                h = t.isf(0.025, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
                means.append(
                    [k, int(label), half, len(v), v.mean(), v.mean() - h, v.mean() + h]
                )
        if k == 0:
            level = decisions["bonf"][1].mean()
        if k == 1:
            for name, mask in [
                ("training", a),
                ("reserve", b),
                ("both", a & b),
                ("reserve_only", ~a & b),
                ("active_pick", selected),
                ("repeat_given_pass", b[a]),
            ]:
                diag.append(
                    [76001, name, mask.sum(), len(mask), *wilson(mask.sum(), len(mask))]
                )
            tight = selected & (reserve * np.sqrt(3) > t.isf(level, 155))
            diag.append([76001, "tighter_hits", tight.sum(), N, tight.mean(), "", ""])
    save(out, "comparison", "k method cutoff outcome count n rate low high", rates)
    save(out, "contrasts", "k left right outcome only_l only_r n diff low high", pairs)
    save(out, "means", "k active half n mean low high", means)
    save(out, "attribution", "k contrast metric estimate low high", attr)
    save(out, "diagnostics", "seed event count total fraction low high", diag)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
