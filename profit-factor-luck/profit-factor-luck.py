#!/usr/bin/env python3
"""How often a break-even strategy shows a good profit factor by luck.

Reproduces the luck tables and the synthetic example in
https://autotradekit.com/guides/what-is-a-good-profit-factor/
Python 3.9+, no packages. Run: python3 profit-factor-luck.py
The probabilities are exact for the model. Only the synthetic example uses random numbers.

Model: trades are independent, every loss is 1R and the average win is PAYOFF.
The win rate is 1 / (1 + PAYOFF), so the true profit factor is exactly 1.
Equal wins: every win is PAYOFF. Uneven wins: win sizes follow an exponential
distribution with the same average, so a few large wins make much of the profit.
Uneven losses: loss sizes also follow an exponential distribution, with an average of 1R.
A sample without a losing trade counts as reaching every level.
"""
import math
import random
import statistics

PAYOFF = 1.5
LENGTHS = (30, 50, 100, 200, 500)
LEVELS = (1.2, 1.5, 2.0)


def binomial(n, p, k):
    return math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
                    + k * math.log(p) + (n - k) * math.log(1 - p))


def poisson_below(k, mean):
    """P(X < k) for a Poisson variable: also the chance that k exponential wins reach `mean`."""
    top = min(k - 1, int(mean))  # the largest term, so nothing important rounds to zero
    peak = math.exp(top * math.log(mean) - mean - math.lgamma(top + 1))
    total = term = peak
    for i in range(top, 0, -1):
        term *= i / mean
        total += term
        if term < 1e-17:
            break
    term = peak
    for i in range(top + 1, k):
        term *= mean / i
        total += term
        if term < 1e-17:
            break
    return min(1.0, total)


def chance(level, trades, payoff=PAYOFF, uneven=False, true_factor=1.0):
    """Chance that `trades` trades show a profit factor of `level` or more."""
    p = true_factor / (true_factor + payoff)
    total = 0.0
    for wins in range(1, trades + 1):
        losses = trades - wins
        if uneven:
            reached = poisson_below(wins, level * losses / payoff) if losses else 1.0
        else:
            reached = float(wins * payoff >= level * losses - 1e-9)
        if reached:
            total += binomial(trades, p, wins) * reached
    return total


def chance_uneven_losses(level, trades, payoff=PAYOFF):
    """The same chance when loss sizes vary as much as win sizes.

    Sums of exponential amounts are gamma variables, so wins / (wins + losses) in average units is a beta variable,
    and its tail is a binomial sum."""
    p = 1 / (1 + payoff)
    x = level / (level + payoff)
    total = binomial(trades, p, trades)
    for wins in range(1, trades):
        # P(Beta(wins, losses) >= x) = P(Binomial(trades - 1, x) <= wins - 1)
        total += binomial(trades, p, wins) * sum(binomial(trades - 1, x, k) for k in range(wins))
    return total


def share(x):
    return "<0.1%" if x < 0.0005 else f"{x:.1%}"


def trades_needed(level, limit):
    """Smallest number of trades where luck reaches `level` less often than `limit`."""
    low, high = 1, 2
    while chance(level, high, uneven=True) >= limit:
        low, high = high, high * 2
    while high - low > 1:
        middle = (low + high) // 2
        if chance(level, middle, uneven=True) < limit:
            high = middle
        else:
            low = middle
    return high


SEED, REPEATS, VARIANTS, HALF, COST = 42, 1000, 20, 100, 0.05


def factor(trades):
    wins, losses = sum(t for t in trades if t > 0), -sum(t for t in trades if t < 0)
    return wins / losses if losses else math.inf


def synthetic(variants, true_factor, rng):
    """Choose the best variant on the first half, then look at its second half, before and after costs."""
    p = true_factor / (true_factor + PAYOFF)

    def series():
        return [-PAYOFF * math.log(1 - rng.random()) if rng.random() < p else -1.0 for _ in range(HALF)]

    first = max(factor(series()) for _ in range(variants))
    second = series()  # trades are independent, so the second half can be drawn after the choice
    return first, factor(second), factor([t - COST for t in second])  # the cost comes off every trade


def main():
    for uneven in (False, True):
        print("Uneven wins" if uneven else "Equal wins")
        for n in LENGTHS:
            print(f"  {n:<4}", *(f"{share(chance(x, n, uneven=uneven)):>7}" for x in LEVELS))
    print("Common values, uneven wins: 30, 100 and 200 trades")
    for level in (1.3, 1.5, 1.7, 2.0):
        print(f"  {level:<4}", *(f"{share(chance(level, n, uneven=True)):>7}" for n in (30, 100, 200)))
    print("Trades needed, uneven wins: chance of luck below 5% and below 1%")
    for level in (1.2, 1.3, 1.5, 2.0, 3.0):
        print(f"  {level:<4}", *(f"{trades_needed(level, limit):7,}" for limit in (0.05, 0.01)))
    print("Average win matters: 1.5 or more over 200 trades, uneven wins")
    for payoff in (0.5, 1.5, 3, 10):
        print(f"  {payoff:<4} {share(chance(1.5, 200, payoff, uneven=True)):>7}")
    print("Uneven wins and losses: 1.5 or more")
    for n in (100, 200):
        print(f"  {n:<4} {share(chance_uneven_losses(1.5, n)):>7}")
    print("A real profit factor of 1.2 shows 1.2 or more, uneven wins")
    print(f"  512  {share(chance(1.2, 512, uneven=True, true_factor=1.2)):>7}")
    print("A real profit factor of 1.5 shows 2.0 or more, uneven wins")
    print(f"  100  {share(chance(2.0, 100, uneven=True, true_factor=1.5)):>7}")
    print("A real profit factor of 1.5 shows a loss, uneven wins")
    for n in LENGTHS:
        print(f"  {n:<4} {share(1 - chance(1.0, n, uneven=True, true_factor=1.5)):>7}")
    print(f"Synthetic example, median of {REPEATS} repeats: first half, second half, after costs")
    rng = random.Random(SEED)
    for name, variants, true_factor in (("lucky", VARIANTS, 1.0), ("real", 1, 1.5)):
        columns = zip(*(synthetic(variants, true_factor, rng) for _ in range(REPEATS)))
        print(f"  {name}", *(f"{statistics.median(c):7.2f}" for c in columns))


if __name__ == "__main__":
    main()
