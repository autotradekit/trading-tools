"""Recalculates a MetaTrader 5 Strategy Tester report from its own list of deals.

Save the report as HTML (English interface), then run
  Windows:       py read-mt5-report.py "report.html"
  Linux, macOS:  python3 read-mt5-report.py "report.html"
Keep the quotes if the path has spaces.
Python 3.9 or newer, no packages. The file is read on your computer and sent nowhere.

A trade here runs from flat to flat: all deals of one symbol from the first entry until its volume is zero again.
With partial closes or several positions at once, one such trade can cover several of the tester's trades.
https://github.com/autotradekit/trading-tools
"""
import html
import random
import re
import sys

COSTS = ("Commission", "Swap", "Profit")


def number(text):
    """'14 661.78' and '6 044.69 (5.56%)' as numbers. A blank cell is zero."""
    found = re.match(r"-?[\d ]*\.?\d+", text.replace("\xa0", " ").strip())
    return float(found.group().replace(" ", "")) if found else 0.0


def read(path):
    """Returns the summary fields and the deals of a report."""
    try:
        with open(path, "rb") as file:
            raw = file.read()
    except OSError as error:
        sys.exit(f"Cannot open {path}: {error.strerror}")
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
            for r in re.findall(r"<tr.*?</tr>", text, re.S)]
    start = next((i for i, r in enumerate(rows) if "Deals" in r), None)
    if start is None:
        sys.exit("No Deals table found. Save the report as HTML with MetaTrader 5 in English.")
    fields = {}
    for row in rows[:start]:
        cells = [c for c in row if c]
        for name, value in zip(cells, cells[1:]):
            if name.endswith(":"):
                fields.setdefault(name[:-1], value)
    head = rows[start + 1]
    deals = [dict(zip(head, r)) for r in rows[start + 2:] if len(r) == len(head) and r[head.index("Time")]]
    return fields, deals


def result(deal):
    return sum(number(deal[c]) for c in COSTS)


def round_trips(deals):
    """Groups deals from flat to flat. Returns (closing time, result, entry volume) per trade and whether anything overlapped.
    Returns no trades when a deal reverses a position or closes it by an opposite one, because it cannot be paired."""
    trips, still_open, overlap = [], {}, False
    for d in deals:
        if d["Type"] not in ("buy", "sell"):
            continue
        if d["Direction"] not in ("in", "out"):
            return [], False
        t = still_open.setdefault(d["Symbol"], {"open": 0.0, "volume": 0.0, "sum": 0.0, "deals": 0})
        volume = number(d["Volume"])
        t["open"] += volume if d["Direction"] == "in" else -volume
        t["volume"] += volume if d["Direction"] == "in" else 0
        t["sum"] += result(d)
        t["deals"] += 1
        if t["open"] < 1e-9:
            overlap |= t["deals"] > 2
            trips.append((d["Time"], t["sum"], t["volume"]))
            del still_open[d["Symbol"]]
    return trips, overlap


def factor(results):
    lost = -sum(r for r in results if r < 0)
    return sum(r for r in results if r > 0) / lost if lost else float("inf")


def show(x):
    """1.00 only when it is exactly that: a factor just off 1 keeps a third decimal."""
    return f"{x:.3f}" if f"{x:.2f}" == "1.00" and x != 1 else f"{x:.2f}"


def drawdown(results, balance):
    """Largest fall of the balance after a peak: money and percent of that peak."""
    peak, worst = balance, (0.0, 0.0)
    for r in results:
        balance += r
        peak = max(peak, balance)
        worst = max(worst, (peak - balance, (peak - balance) / peak * 100))
    return worst


def by_luck(results, runs=20_000, seed=1):
    """Share of random samples that earn as much although their average trade is moved to zero."""
    rng, mean = random.Random(seed), sum(results) / len(results)
    centred, total = [r - mean for r in results], sum(results)
    return sum(sum(rng.choices(centred, k=len(centred))) >= total for _ in range(runs)) / runs


def main(path):
    fields, deals = read(path)
    trades = [d for d in deals if d["Type"] in ("buy", "sell")]
    other = [d for d in deals if d["Type"] not in ("buy", "sell")][1:]
    trips, overlap = round_trips(deals)
    results = [r for _, r, _ in trips]
    net, deposit = sum(result(d) for d in trades), number(fields["Initial Deposit"])
    exits = [result(d) for d in trades if d["Direction"] == "out"]

    def line(name, value):
        print(f"{name:<44}{value}")

    line("Report", f"{fields['Expert']}, {fields['Symbol']}, {fields['Period']}")
    line("Net profit: report / sum of deals", f"{number(fields['Total Net Profit']):.2f} / {net:.2f}")
    line("Commission / swap / price result", " / ".join(f"{sum(number(d[c]) for d in trades):.2f}" for c in COSTS))
    if other:
        line("Other balance operations", f"{sum(result(d) for d in other):.2f}")
    money, percent = drawdown([result(d) for d in trades], deposit)
    line("Balance drawdown: report / recalculated", f"{fields['Balance Drawdown Maximal']} / {money:.2f} ({percent:.2f}%)")
    equity = number(fields["Equity Drawdown Maximal"])
    if equity:
        line("Net profit / equity drawdown", f"{net / equity:.2f} (Recovery Factor in the report: {fields['Recovery Factor']})")
    if not trips:
        print("No results per trade: there are no closed trades, or some deals reverse a position or close it by an opposite one.")
        return
    line("Trades: report / flat to flat", f"{fields['Total Trades']} / {len(trips)}")
    line("Winning: closing deal / whole trade", f"{sum(r > 0 for r in exits)} / {sum(r > 0 for r in results)}")
    line("Profit factor: report / whole trades", f"{fields['Profit Factor']} / {show(factor(results))}")
    best = sorted(results, reverse=True)
    for k in (1, 3, 5, 10):
        if k < len(best):
            line("Without the best trade" if k == 1 else f"Without the {k} best trades", f"{sum(best[k:]):.2f}, profit factor {show(factor(best[k:]))}")
    volumes = [v for _, _, v in trips]
    line("Entry volume: smallest / largest", f"{min(volumes):.2f} / {max(volumes):.2f}, {volumes.count(min(volumes))} trades at the smallest")
    months = {}
    for time, r, _ in trips:
        months[time[:7]] = months.get(time[:7], 0) + r
    line("Months with a profit", f"{sum(r > 0 for r in months.values())} of {len(months)}")
    if net > 0:
        line("Same profit from luck alone", f"{by_luck(results) * 100:.1f}% of 20,000 samples")
    if overlap:
        print("Some trades here cover several deals. Read the results per trade with care.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(errors="replace")
    main(sys.argv[1])
