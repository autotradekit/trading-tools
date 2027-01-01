"""Report first sampled crossing and endpoints of pointwise uncertainty."""

import csv
import sys
from pathlib import Path

root = Path(sys.argv[1])
with (root / "rates.csv").open() as f:
    grid = [
        (i, d)
        for i, d in enumerate(csv.DictReader(f), 2)
        if d["model"] == "iid" and d["k"] == "1" and d["outcome"] == "hit"
    ]
with (root / "thresholds.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        "years method target possible estimate supported rate low high rates_line".split()
    )
    for y, m in dict.fromkeys((d["years"], d["method"]) for _, d in grid):
        rows = sorted(
            [(i, d) for i, d in grid if (d["years"], d["method"]) == (y, m)],
            key=lambda item: float(item[1]["A"]),
        )
        assert len(rows) == 16
        for target in (0.5, 0.8):

            def crossing(col):
                return next(
                    ((i, d) for i, d in rows if float(d[col]) >= target),
                    ("", {"A": ">4"}),
                )

            i, d = crossing("rate")
            out.writerow(
                [
                    y,
                    m,
                    target,
                    crossing("high")[1]["A"],
                    d["A"],
                    crossing("low")[1]["A"],
                    *[d.get(v, "") for v in ("rate", "low", "high")],
                    i,
                ]
            )

with (root / "history.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        "years A method rate low high includes50 includes80 rates_line".split()
    )
    for i, row in sorted(
        grid, key=lambda item: (float(item[1]["years"]), float(item[1]["A"]))
    ):
        lo, hi = float(row["low"]), float(row["high"])
        out.writerow(
            [row[k] for k in ("years", "A", "method", "rate", "low", "high")]
            + [int(lo <= target <= hi) for target in (0.5, 0.8)]
            + [i]
        )
