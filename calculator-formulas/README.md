# calculator-formulas

The formulas behind ten calculators on [autotradekit.com](https://autotradekit.com/tools/), as TypeScript modules without packages.

| Module | Formulas | Calculators |
|---|---|---|
| `forex.ts` | Pip value, lot size rounded down, swap cost | [Pip](https://autotradekit.com/tools/pip-calculator/), [lot size](https://autotradekit.com/tools/lot-size-calculator/), [swap](https://autotradekit.com/tools/swap-calculator/) |
| `gold.ts` | Gold pip value, profit and pips between two prices, lots from a stop in dollars, the balance a minimum lot needs | [Gold pips and lot size](https://autotradekit.com/tools/gold-lot-size-calculator/) |
| `risk.ts` | Position size with fees and slippage, isolated liquidation price, highest leverage for a stop, Kelly fraction | [Position size](https://autotradekit.com/tools/position-size-calculator/), [Kelly criterion](https://autotradekit.com/tools/kelly-criterion-calculator/) |
| `kelly.ts` | Range of the Kelly fraction for a limited number of trades, drawdown odds | [Kelly criterion](https://autotradekit.com/tools/kelly-criterion-calculator/) |
| `bots.ts` | Grid bot profit, minimum investment and loss outside the range, DCA bot (long and short) averages, break-even and stop | [Grid bot](https://autotradekit.com/tools/grid-bot-calculator/), [DCA bot](https://autotradekit.com/tools/dca-bot-calculator/) |
| `prop.ts` | Loss limits of a prop firm account, simulation of a challenge | [Prop firm drawdown](https://autotradekit.com/tools/prop-firm-drawdown-calculator/), [pass probability](https://autotradekit.com/tools/prop-challenge-pass-probability/) |

## Run it

Node.js 22.18, 24 or newer runs the files as they are. In this folder:

```
node example.ts
```

## Output

```
EURUSD, 1 lot: 10.00 USD per pip
Risk 1% of 10,000 with a 30-pip stop: 0.33 lots
Risk 1% of 5,000, entry 60,000, stop 58,800, fee 0.055%: 0.03952 BTC
Estimated liquidation at 10x, 0.5% maintenance: 54271.36
Kelly for 55% wins and a payoff of 1.5: 25.0%
The same after only 100 trades: from 8.7% to 40.6%
Grid 50,000 to 70,000, 20 grids, fee 0.1%: 1.25% to 1.80% per grid
DCA bot, 5 safety orders: 273.75 in total, last order 13.19% below the start
50K account, 5% trailing loss, peak 51,200, balance 50,400: 1700.00 left
Challenge, 10% target, 10% loss limit, 5% daily, 45% wins at 1.5R, 1% risk: 84.8% of runs pass
```

[example.ts](example.ts) shows how each function is called. To use a formula in your project, copy its module; `kelly.ts` also needs `prop.ts` and `risk.ts`.

## How the formulas are checked

```
node --test
```

- [reference/calc_ref.py](reference/calc_ref.py) is a separate version of the main formulas in Python. The TypeScript results must match its [saved cases](reference/golden_vectors.json) to within one billionth, relative for values above 1.
- Liquidation prices, targets and bot results are compared with worked examples published by Bybit and Bitsgap.
- The grid bot result outside its range is compared with a walk through every order of 500 random grids.
- The rules of a challenge are checked on runs with only wins or only losses, where the result is known.
- The challenge simulation must agree with the exact gambler's ruin formula within 1.5 percentage points.

## Conventions and limits

- Rates and fees are fractions: `0.00055` is 0.055%. Arguments with `Pct` in the name are percentages.
- The value of a pip depends on `quoteToAccount`, the value of one unit of the quote currency in the currency of your account.
- The liquidation price is an estimate for isolated margin without the deductions of higher position tiers. Your exchange may calculate it differently.
- DCA deviations are measured from the start price, as in 3Commas.
- The simulation treats trades as independent, with one fixed win and one fixed loss. Real results vary more.
- Instrument sizes and prop firm rules differ between companies. Check yours.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
