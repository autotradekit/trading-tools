# mt5-test-reports

Two MetaTrader 5 Strategy Tester reports for checking programs that read such reports. Both contain what simple parsers often get wrong: commission at entry and exit, swap and positions closed in parts.

| | C.html | D.html |
|---|---|---|
| Origin | **Synthetic**: made-up deals in the layout of a real report | Real test of `PartialCloseSample.mq5` |
| Positions / trades in the report | 8 / 9 | 116 / 232 |
| Net profit | 893.00 | -1 472.35 |
| Commission | -60.00 | -812.00 |
| Swap | -72.00 | -49.85 |
| Largest fall in balance | 3 061.50 (3.03%) | 4 495.75 (4.38%) |

**C** is small enough to check by hand. If a program loses one of the costs, its net profit shows which one:

| Lost cost | Net profit |
|---|---|
| none | 893.00 |
| entry commission | 928.00 |
| exit commission | 918.00 |
| all commission | 953.00 |
| swap | 965.00 |
| all costs | 1 025.00 |

Its prices are invented. Equity drawdown equals balance drawdown, and lines that need ticks (Sharpe Ratio, correlations and others) are 0. Do not present it as a trading result.

**D** ran on EURUSD, H1, 2025.01.01 - 2025.04.01, every tick based on real ticks, 100000 USD, leverage 1:100, no delay, commission 3.50 USD per lot at entry and at exit, MetaQuotes demo server, build 6416. One run on December 24, 2026. The Expert Advisor opens by the clock, closes half after 6 bars and the rest after 12. It is a test file, not a strategy.

Three more real reports are in [read-mt5-report/samples](../read-mt5-report/samples/). Recalculate any of them with [read-mt5-report](../read-mt5-report/):

```
python3 read-mt5-report/read-mt5-report.py mt5-test-reports/D.html
```

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
