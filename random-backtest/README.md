# random-backtest

Backtests on random prices, where no strategy can have an edge. It shows how much false profit common backtest errors create: entering on the bar that gave the signal, choosing the best of many variants, and guessing whether the stop or the target came first inside a bar.

Python 3.9 or newer, no packages. The random seed is fixed, so the output is always the same.

```
python3 random-backtest.py
```

## Output

```
1 year(s), 500 random markets, annualized Sharpe
  same bar, average          21.1
  next bar, average           0.0
  next bar and cost          -0.3
  next bar, best of 500       3.2
5 year(s), 500 random markets, annualized Sharpe
  same bar, average          21.0
  next bar, average           0.0
  next bar and cost          -0.3
  next bar, best of 500       1.3
Stop and target inside one bar, average result per trade in R
  real path                  0.00
  target first               0.25
  stop first                -0.25
  nearer extreme first       0.00
  bars with both prices       25%
  nearer extreme was right    62%
```

## The model

- 500 independent random markets with daily bars and a daily volatility of 1%. Every day opens at the previous close.
- The signal is the direction of the day's bar, known only at its close.
- The cost is 0.02% per round trip.
- Inside a bar, the price moves in 400 random steps. The stop and the target are equally far away.

Real markets are not random walks, so these numbers show the size of the errors, not the result of a real strategy.

The guide [Why Your Backtest Lies](https://autotradekit.com/guides/why-your-backtest-lies/) explains each line.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
