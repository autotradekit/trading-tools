"""Weekly strategy selection experiment. All rates are fractions."""

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from scipy.signal import lfilter
from scipy.special import ndtri
from scipy.stats import beta, t

YEAR = np.sqrt(52)
NAMES = ("iid", "ar-.4", "ar-.1", "ar+.1", "ar+.4", "garch", "t5", "regimes")
METHODS = ("full", "split", "walk", "bonf", "dsr", "hac")
BINS = np.r_[-np.inf, np.arange(-3, 5.1, 0.5), np.inf]


def noise(rng, model, batch, width, n):
    shape = (batch, width + 1, n)
    z = (
        rng.standard_t(5, shape) * np.sqrt(0.6)
        if model == 6
        else rng.standard_normal(shape)
    )
    f = z[:, 0]
    x = (z[:, 1:] + f[:, None]) / np.sqrt(2)
    if 1 <= model <= 4:
        phi = (-0.4, -0.1, 0.1, 0.4)[model - 1]
        x[..., 1:] *= np.sqrt(1 - phi**2)
        return lfilter([1.0], [1.0, -phi], x)
    if model == 5:
        h = np.ones(batch)
        for j in range(n):
            x[:, :, j] *= np.sqrt(h[:, None])
            h = 0.0126 + h * (0.1022 * f[:, j] ** 2 + 0.8852)
    if model == 7:
        levels = rng.choice([0.5, np.sqrt(1.75)], (batch, 1, (n + 12) // 13))
        x *= levels.repeat(13, axis=-1)[..., :n]
    return x


def nw(y):
    u = y - y.mean(1, keepdims=True)
    ss = (u * u).sum(1)
    for j in range(1, 9):
        ss += 2 * (1 - j / 9) * (u[:, j:] * u[:, :-j]).sum(1)
    return np.sqrt(ss / (y.shape[1] - 1))


def moments(y):
    return y.mean(-1), y.std(-1, ddof=1)


def decide(x, cases):
    b, _, n = x.shape
    m = n // 2
    reserve = n - m
    third = 3 * n // 4
    i = np.arange(b)
    mu, sd = moments(x)
    early, se = moments(x[..., :m])
    mid, sm = moments(x[..., n // 4 : third])
    whole, half, strict = t.isf([0.05, 0.05, 0.0005], [n - 1, reserve - 1, n - 1])
    benchmark = (1 - np.euler_gamma) * ndtri(1 - 1 / 50.5) + np.euler_gamma * ndtri(
        1 - 1 / (50.5 * np.e)
    )
    for a, k in cases:
        shift = (np.arange(100) < k) * a / YEAR
        scores = (mu + shift) / sd
        best = scores.argmax(1)
        s = scores[i, best]
        train = (early + shift) / se
        first = train.argmax(1)
        last = ((mid + shift) / sm).argmax(1)
        test = x[i, first, m:] + shift[first, None]
        walk = np.column_stack(
            (test[:, : third - m], x[i, last, third:] + shift[last, None])
        )
        z = (x[i, best] - mu[i, best, None]) / x[i, best].std(1)[:, None]
        den = 1 - (z**3).mean(1) * s + ((z**4).mean(1) - 1) * s * s / 4
        dsr = (s - benchmark * scores.std(1, ddof=1)) * np.sqrt((n - 1) / den)
        split = test.mean(1) / test.std(1, ddof=1)
        yes = np.array(
            [
                s * np.sqrt(n) > whole,
                split * np.sqrt(reserve) > half,
                walk.mean(1) * np.sqrt(reserve) / walk.std(1, ddof=1) > half,
                s * np.sqrt(n) > strict,
                dsr > ndtri(0.95),
                test.mean(1) * np.sqrt(reserve) / nw(test) > half,
            ]
        )
        real = np.array([best, first, last, best, best, first]) < k
        flags = np.array([yes & real, yes & ~real, ~yes], dtype=int)
        yield flags @ flags.transpose(0, 2, 1), (
            first < k,
            train[i, first] * YEAR,
            split * YEAR,
        )


def wilson(k, n):
    if not n:
        return ("",) * 3
    z = ndtri(0.975)
    p = k / n
    c = (k + z * z / 2) / (n + z * z)
    h = z * np.sqrt(k * (1 - p) + z * z / 4) / (n + z * z)
    return p, max(0.0, c - h), min(1.0, c + h)


def paired(left, right, n):
    def bound(k):
        return (
            beta.ppf(0.0125, k, n - k + 1) if k else 0.0,
            beta.ppf(0.9875, k + 1, n - k) if k < n else 1.0,
        )

    l, u = bound(left)
    v, w = bound(right)
    return (left - right) / n, l - w, u - v


def grid(model, years):
    cases = [(0, 0)] + [(a, k) for a in (0.5, 1) for k in (1, 5, 100)]
    if not model:
        cases += [(a, 1) for a in np.arange(0.25, 4.1, 0.25) if a not in (0.5, 1)]
    return cases


def simulate(out, full):
    count = 64 if full else 1
    rates, pairs, hist, checks = [], [], [], []
    for model, name in enumerate(NAMES):
        for years in ([2, 4, 6, 8, 10] if not model else [6]):
            cases = grid(model, years)
            sums = np.zeros((len(cases), 3, 6, 6), dtype=int)
            bins = np.zeros((2, 2, len(BINS) - 1), dtype=int)
            for j in range(count):
                rng = np.random.default_rng([73001 if full else 73003, model, years, j])
                x = noise(rng, model, 64, 100, 52 * years)
                for h, (joint, (active, train, test)) in enumerate(decide(x, cases)):
                    sums[h] += joint
                    if not model and years == 6 and cases[h] == (1, 1):
                        for label in range(2):
                            for part, sr in enumerate((train, test)):
                                bins[label, part] += np.histogram(
                                    sr[active == label], BINS
                                )[0]
            for (a, k), counts in zip(cases, sums):
                key = [name, years, a, k]
                for idx, method in enumerate(METHODS):
                    good, bad, none = counts[:, idx, idx]
                    for outcome, value in zip(
                        ("hit", "false", "reject", "precision"), (good, bad, none, good)
                    ):
                        n = good + bad if outcome == "precision" else count * 64
                        rates.append(
                            [*key, method, outcome, value, n, *wilson(value, n)]
                        )
                for l, r, event in [(1, 5, 1), (1, 3, 0)]:
                    mat = counts[event]
                    p, q = mat[l, l] - mat[l, r], mat[r, r] - mat[l, r]
                    pairs.append(
                        [
                            *key,
                            METHODS[l],
                            METHODS[r],
                            ("hit", "false")[event],
                            p,
                            q,
                            count * 64,
                            *paired(p, q, count * 64),
                        ]
                    )
            if bins.sum():
                for (label, part, h), val in np.ndenumerate(bins):
                    hist.append(
                        [label, ("train", "test")[part], BINS[h], BINS[h + 1], val]
                    )
            save(
                out,
                "rates",
                "model years A k method outcome count n rate low high",
                rates,
            )
            save(
                out,
                "pairs",
                "model years A k left right outcome only_l only_r n diff low high",
                pairs,
            )
            print(name, years, count * 64, flush=True)
        n = 1000000 if full else 10000
        y = (
            noise(np.random.default_rng([73002, model]), model, 1, 1, n).ravel()
            + 1 / YEAR
        )
        checks.append(
            [
                name,
                n,
                y.mean() * YEAR / y.std(ddof=1),
                y.std(ddof=1),
                np.corrcoef(y[1:], y[:-1])[0, 1],
                np.corrcoef(y[1:] ** 2, y[:-1] ** 2)[0, 1],
            ]
        )
    save(out, "long", "model n annual_sr sd lag1 squared_lag1", checks)
    save(out, "bins", "active half lower upper count", hist)
    if full and any(abs(v - 1) > 0.06 for row in checks for v in row[2:4]):
        raise ValueError(checks)
    files = [out / (s + ".csv") for s in ("rates", "pairs", "bins", "long")]
    (out / "SHA256SUMS").write_text(
        "".join(
            hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n"
            for f in files
        )
    )


def save(out, name, header, rows):
    with (out / (name + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([f"{x:.9g}" if isinstance(x, float) else x for x in row])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    simulate(args.out, args.full)
