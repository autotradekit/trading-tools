# simple-ea

A short Expert Advisor for MetaTrader 5 that shows the three decisions every EA makes: signal, stop and lot size. It is written to be read. It lost money in both years we tested, so do not trade it.

## Rules

- **Signal:** the 20-bar exponential average crosses the 50-bar one, on closed bars. An opposite cross closes the trade and opens a new one.
- **Stop:** two average bar ranges (ATR, 14 bars) from the entry.
- **Size:** the lots that lose 0.5% of the balance at the stop, rounded down to the volume step. If the smallest lot risks more, there is no trade.

Commission, swap and slippage are not part of the size, so a real loss is larger than 0.5%.

## Use it

1. In MetaTrader 5 choose **File**, then **Open Data Folder**, and put `SimpleCrossEA.mq5` in `MQL5/Experts`.
2. Open it in MetaEditor and press **F7** to compile it.
3. Choose it in the Strategy Tester.

## Test results

EURUSD, H1, every tick based on real ticks, $100,000, leverage 1:100, no delay, commission $3.50 per lot at entry and at exit, MetaQuotes demo server, build 6416. The rules and both periods were set before the first result, and no input was changed.

| | 2024 | 2025 |
|---|---|---|
| Net profit | -20,651.84 | -3,720.35 |
| Profit factor | 0.51 | 0.90 |
| Trades | 132 | 112 |
| Winning trades | 20.45% | 27.68% |
| Equity drawdown | 21.43% | 15.27% |

The original reports are in `reports/`. [read-mt5-report](../read-mt5-report/) recalculates them:

```
python3 read-mt5-report/read-mt5-report.py simple-ea/reports/SimpleCrossEA-2025.html
```

## Limits

There is no limit on the spread, no trading hours, no daily loss limit and no second attempt after a rejected order. On a netting account, a manual trade on the same symbol merges with the position of the EA.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
