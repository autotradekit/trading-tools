# read-mt5-report

Recalculates a MetaTrader 5 Strategy Tester report from its own list of deals and shows what the report does not: the result without the best trades, how many trades won after all their costs, and how often luck alone would earn as much.

One Python file. Python 3.9 or newer, no packages. It reads the report on your computer and sends nothing anywhere.

What the numbers mean, line by line: [How to read an MT5 Strategy Tester report](https://autotradekit.com/guides/mt5-strategy-tester-report/).

## Use it

1. In MetaTrader 5 in English, open the **Backtest** tab of the Strategy Tester, right-click the results and choose **Report**, then **HTML**.
2. Put `read-mt5-report.py` and the report in one folder and open a terminal there.
3. Run it:

```
py read-mt5-report.py "report.html"          # Windows
python3 read-mt5-report.py "report.html"     # Linux, macOS
```

## Example

The output for `samples/B.html`:

```
Report                                      Moving Average, EURUSD, H1 (2025.01.01 - 2025.12.31)
Net profit: report / sum of deals           14661.78 / 14661.78
Commission / swap / price result            -2145.90 / -185.79 / 16993.47
Balance drawdown: report / recalculated     6 044.69 (5.56%) / 6044.69 (5.56%)
Net profit / equity drawdown                1.65 (Recovery Factor in the report: 1.65)
Trades: report / flat to flat               287 / 287
Winning: closing deal / whole trade         84 / 82
Profit factor: report / whole trades        1.44 / 1.44
Without the best trade                      8378.14, profit factor 1.25
Without the 3 best trades                   -164.91, profit factor 0.995
Without the 5 best trades                   -3914.73, profit factor 0.88
Without the 10 best trades                  -11096.87, profit factor 0.67
Entry volume: smallest / largest            0.01 / 2.05, 101 trades at the smallest
Months with a profit                        10 of 12
Same profit from luck alone                 10.2% of 20,000 samples
```

## How it counts

- **Trade:** all deals of one symbol from the first entry until its volume is zero again. With partial closes or several positions at once, one such trade can cover several of the tester's trades, and the script says so.
- **Winning, whole trade:** the entry commission is part of the trade. MetaTrader counts only the closing deal.
- **Luck:** every result is shifted by the same amount so that the average trade earns nothing. Then as many trades are drawn at random, 20,000 times. The line shows how often such a sample earns at least the profit of the report. It assumes that trades are independent.

## Limits

- Reads HTML reports of the MetaTrader 5 Strategy Tester in English. Tested with build 6416.
- Results per trade are left out if a deal reverses a position or closes it by an opposite one.
- Equity drawdown, Sharpe Ratio and Margin Level cannot be recalculated from the deals.

## Sample reports

| File | Expert Advisor | Commission |
|---|---|---|
| `samples/A.html` | MACD Sample | none |
| `samples/B0.html` | Moving Average | none |
| `samples/B.html` | Moving Average | $3.50 per lot at entry and at exit |

EURUSD, H1, 2025, every tick based on real ticks, MetaQuotes demo server. These are examples for reading a report, not strategies to trade.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
