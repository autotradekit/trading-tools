"""One setting per worker. Keep batches deterministic regardless of job order."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from experiment import BINS, METHODS, NAMES, decide, grid, noise, paired, save, wilson

N = 32768
EVENTS = ("hit", "false", "reject")


def panels(model, weeks):
    for j in range(N // 64):
        rng = np.random.default_rng([76001, model, weeks, j])
        yield noise(rng, model, 64, 100, weeks)


def setting(key):
    model, weeks = key
    years = weeks / 52
    cases = grid(model, years)
    sums = np.zeros((len(cases), 3, 6, 6), dtype=int)
    bins = np.zeros((2, 2, len(BINS) - 1), dtype=int)
    for x in panels(model, weeks):
        for h, (joint, (active, train, test)) in enumerate(decide(x, cases)):
            sums[h] += joint
            if key == (0, 312) and cases[h] == (1, 1):
                for label in range(2):
                    for part, sr in enumerate((train, test)):
                        bins[label, part] += np.histogram(sr[active == label], BINS)[0]
    rates, pairs = [], []
    for (a, k), counts in zip(cases, sums):
        prefix = [NAMES[model], years, a, k]
        for idx, method in enumerate(METHODS):
            good, bad, none = counts[:, idx, idx]
            for event, val in zip((*EVENTS, "precision"), (good, bad, none, good)):
                n = good + bad if event == "precision" else N
                rates.append([*prefix, method, event, val, n, *wilson(val, n)])
        for l, r, event in [(1, 5, 1), (1, 3, 0)]:
            mat = counts[event]
            p, q = mat[l, l] - mat[l, r], mat[r, r] - mat[l, r]
            pairs.append(
                [
                    *prefix,
                    METHODS[l],
                    METHODS[r],
                    EVENTS[event],
                    p,
                    q,
                    N,
                    *paired(p, q, N),
                ]
            )
    print(NAMES[model], years, N, flush=True)
    return rates, pairs, bins


def run(out, jobs):
    keys = [(0, w) for w in [312, 104, 208, 416, 520]]
    keys += [(i, 312) for i in range(1, len(NAMES))]
    keys += [(0, w) for w in range(104, 521, 13) if w % 104]
    results = {}
    with ProcessPoolExecutor(jobs) as pool:
        for key, rows in zip(keys, pool.map(setting, keys)):
            results[key] = rows
            if key == (0, 312):
                hist = [
                    [label, ("train", "test")[part], BINS[h], BINS[h + 1], val]
                    for (label, part, h), val in np.ndenumerate(rows[2])
                ]
                save(out, "bins", "active half lower upper count", hist)
    for i, (name, header) in enumerate(
        [
            ("rates", "method outcome count n rate low high"),
            ("pairs", "left right outcome only_l only_r n diff low high"),
        ]
    ):
        save(
            out,
            name,
            "model years A k " + header,
            (row for key in keys for row in results[key][i]),
        )
    checks = []
    for model, name in enumerate(NAMES):
        rng = np.random.default_rng([76002, model])
        y = noise(rng, model, 1, 1, 1000000).ravel() + 1 / np.sqrt(52)
        checks.append(
            [
                name,
                len(y),
                y.mean() * np.sqrt(52) / y.std(ddof=1),
                y.std(ddof=1),
                np.corrcoef(y[1:], y[:-1])[0, 1],
                np.corrcoef(y[1:] ** 2, y[:-1] ** 2)[0, 1],
            ]
        )
    save(out, "long", "model n annual_sr sd lag1 squared_lag1", checks)
    if any(abs(v - 1) > 0.06 for row in checks for v in row[2:4]):
        raise ValueError(checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    run(args.out, args.jobs)
