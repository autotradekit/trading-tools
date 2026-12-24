#!/usr/bin/env python3
"""Backtests on random prices, where no strategy can have an edge.

Reproduces every simulated number in https://autotradekit.com/guides/why-your-backtest-lies/
Python 3.9+, no packages. Run: python3 random-backtest.py
"""
import math
import random
import statistics

SEED = 42
MARKETS = 500      # independent random markets, or 500 strategy variants with no edge
YEAR = 252         # daily bars in a year
VOLATILITY = 0.01  # standard deviation of one day: 1%
COST = 0.0002      # 0.02% per round trip


def sharpe(returns):
    """Annualized, risk-free rate 0, sample standard deviation."""
    return statistics.fmean(returns) / statistics.stdev(returns) * math.sqrt(YEAR)


def same_bar_and_next_bar(rng, days):
    """Each day opens at the previous close and moves by a random amount.

    Signal: the direction of the day's bar, known only at its close.
    Same bar: buy or sell at the open of that bar. Next bar: at the next open.
    """
    moves = [rng.gauss(0, VOLATILITY) for _ in range(days + 1)]
    signals = [1 if m > 0 else -1 for m in moves]
    same = [s * m for s, m in zip(signals[1:], moves[1:])]
    following = [s * m for s, m in zip(signals[:-1], moves[1:])]
    return same, following


def experiment(years, rng):
    same, following, paid = [], [], []
    for _ in range(MARKETS):
        a, b = same_bar_and_next_bar(rng, YEAR * years)
        same.append(sharpe(a))
        following.append(sharpe(b))
        paid.append(sharpe([r - COST for r in b]))
    return same, following, paid


def inside_the_bar(rng, bars=20_000, steps=400, distance=10):
    """Long at the open, 400 random steps in the bar (standard deviation 20 steps),
    stop and target 10 steps away, half a standard deviation.

    Returns the average result per trade, in units of risk, when a bar holding both
    prices is resolved by the real path, target first, stop first, or the rule
    "the extreme nearer to the open came first" (a tie is settled at random).
    A trade that reaches neither price closes at the end of the bar.
    """
    total = {"real path": 0.0, "target first": 0.0, "stop first": 0.0, "nearer extreme first": 0.0}
    both = right = 0
    for _ in range(bars):
        price = high = low = first = 0
        bits = rng.getrandbits(steps)
        for _ in range(steps):
            price += 1 if bits & 1 else -1
            bits >>= 1
            if price > high:
                high = price
            elif price < low:
                low = price
            if not first and abs(price) == distance:
                first = 1 if price > 0 else -1
        hit_target, hit_stop = high >= distance, low <= -distance
        if hit_target and hit_stop:
            both += 1
            nearer = 1 if high < -low else -1 if high > -low else rng.choice((1, -1))
            right += nearer == first
            for name, result in zip(total, (first, 1, -1, nearer)):
                total[name] += result
        else:
            result = 1 if hit_target else -1 if hit_stop else price / distance
            for name in total:
                total[name] += result
    return {k: v / bars for k, v in total.items()}, both / bars, right / both


def main():
    rng = random.Random(SEED)
    for years in (1, 5):
        same, following, paid = experiment(years, rng)
        print(f"{years} year(s), {MARKETS} random markets, annualized Sharpe")
        for name, value in (
            ("same bar, average", statistics.fmean(same)),
            ("next bar, average", statistics.fmean(following)),
            ("next bar and cost", statistics.fmean(paid)),
            (f"next bar, best of {MARKETS}", max(following)),
        ):
            print(f"  {name:<24} {round(value, 1) + 0.0:6.1f}")
    result, both, right = inside_the_bar(rng)
    print("Stop and target inside one bar, average result per trade in R")
    for name, value in result.items():
        print(f"  {name:<24} {round(value, 2) + 0.0:6.2f}")
    print(f"  bars with both prices    {both:6.0%}")
    print(f"  nearer extreme was right {right:6.0%}")


if __name__ == "__main__":
    main()
