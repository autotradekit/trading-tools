"""Post hoc diagnostics on the original six-year draws. Write CSV to stdout."""

import csv
import sys

import numpy as np
from scipy.stats import t

from attribution import panel
from experiment import noise, wilson


def replay(key):
    for j in range(64):
        rng = np.random.default_rng([*key, j])
        yield panel(noise(rng, 0, 64, 100, 312), 1)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("seed event count total fraction low high".split())
    train, reserve, *_, active = np.hstack(list(replay([74001])))
    cut = t.isf(0.05, 155) / np.sqrt(3)
    a, b = train > cut, reserve > cut
    for name, mask in (
        ("training", a),
        ("reserve", b),
        ("both", a & b),
        ("reserve_only", ~a & b),
        ("active_pick", active),
    ):
        writer.writerow(
            [74001, name, int(mask.sum()), len(a), *wilson(mask.sum(), len(a))]
        )
    writer.writerow(
        [
            74001,
            "repeat_given_pass",
            (a & b).sum(),
            a.sum(),
            *wilson((a & b).sum(), a.sum()),
        ]
    )
    _, reserve, *_, active = np.hstack(list(replay([73001, 0, 6])))
    # The cutoff uses an observed null frequency. No fixed-cutoff interval.
    hits = (reserve > t.isf(109 / 4096, 155) / np.sqrt(3)) & (active == 1)
    writer.writerow([73001, "tighter_hits", hits.sum(), len(hits), hits.mean(), "", ""])
