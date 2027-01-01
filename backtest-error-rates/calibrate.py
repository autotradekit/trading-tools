"""Exact Gaussian null in coordinates along the mean and residual factor."""

import csv
import sys

import numpy as np
from scipy.stats import binom


def maxima(rng, size):
    shared = rng.normal(size=(size, 1))
    length = np.sqrt(rng.chisquare(311, (size, 1)))
    shape = (size, 100)
    numerator = shared + rng.normal(size=shape)
    residual = (length + rng.normal(size=shape)) ** 2 + rng.chisquare(310, shape)
    return (numerator * np.sqrt(311 / residual)).max(axis=1)


if __name__ == "__main__":
    generator = np.random.default_rng(76000)
    sample = np.sort(np.concatenate([maxima(generator, 1024) for _ in range(128)]))
    n = len(sample)
    lo, hi = binom.ppf([0.025, 0.975], n, 0.95).astype(int)
    rank = int(np.ceil(0.95 * n))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("n rank lower_rank upper_rank cutoff low high".split())
    writer.writerow([n, rank, lo, hi + 1, sample[rank - 1], sample[lo - 1], sample[hi]])
