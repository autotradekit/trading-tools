# AutoTradeKit trading tools

Free scripts and formulas for checking automated trading strategies. Each tool has its own folder with documentation, and every published output is covered by a test.

| Tool | What it does |
|---|---|
| [read-mt5-report](read-mt5-report/) | Recalculates a MetaTrader 5 Strategy Tester report from its deals and shows the result without the best trades |
| [mt5-test-reports](mt5-test-reports/) | Two MetaTrader 5 reports with known answers for checking programs that read them |
| [backtest-error-rates](backtest-error-rates/) | Reproduce six tests on simulated strategies and measure missed edges and false approvals |
| [random-backtest](random-backtest/) | Shows how much false profit common backtest errors create on random prices |
| [profit-factor-luck](profit-factor-luck/) | Calculates how often a break-even strategy shows a good profit factor by luck |
| [histdata-clock](histdata-clock/) | Shows what the clock of a HistData file really says and finds repeated or missing hours |
| [simple-ea](simple-ea/) | A short MetaTrader 5 Expert Advisor for learning: signal, stop and lot size, with two test reports that lost money |
| [calculator-formulas](calculator-formulas/) | Formulas of ten calculators in TypeScript: lot and position size, liquidation, Kelly, grid and DCA bots, prop firm limits |

The backtest error study uses Python 3.12, NumPy and SciPy. Other scripts need only Python 3.9 or newer, the formulas only Node.js 22.18, 24 or newer, the Expert Advisor MetaTrader 5. They install nothing, run on your computer and send nothing anywhere.

## Download

Select **Code**, then **Download ZIP**, or clone the repository:

```
git clone https://github.com/autotradekit/trading-tools.git
```

## Tests

```
python3 -m unittest discover tests
cd calculator-formulas && node --test
```

## Calculators and guides

[autotradekit.com](https://autotradekit.com) has free calculators and the guides that use these scripts.

Found an error? Open an issue with the command, its output and what you expected. Remove account numbers and names from a report before you attach it.

## License

[MIT](LICENSE). The tools explain test results. They are not trading advice.
