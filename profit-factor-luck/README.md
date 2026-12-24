# profit-factor-luck

Calculates how often a break-even strategy shows a good profit factor by luck, and how many trades it takes to make that unlikely.

Python 3.9 or newer, no packages. The probabilities are exact for the model. Only the synthetic example at the end uses random numbers, with a fixed seed.

```
python3 profit-factor-luck.py
```

## Output

```
Equal wins
  30     28.5%   17.5%    2.1%
  50     23.4%    9.8%    0.8%
  100    17.9%    2.7%   <0.1%
  200    11.0%    0.3%   <0.1%
  500     2.0%   <0.1%   <0.1%
Uneven wins
  30     32.6%   17.2%    5.3%
  50     29.0%   11.6%    2.0%
  100    22.6%    4.8%    0.2%
  200    14.9%    1.0%   <0.1%
  500     5.2%   <0.1%   <0.1%
Common values, uneven wins: 30, 100 and 200 trades
  1.3    26.6%   14.1%    6.7%
  1.5    17.2%    4.8%    1.0%
  1.7    10.9%    1.4%    0.1%
  2.0     5.3%    0.2%   <0.1%
Trades needed, uneven wins: chance of luck below 5% and below 1%
  1.2      512   1,033
  1.3      242     489
  1.5       98     198
  2.0       32      65
  3.0       12      25
Average win matters: 1.5 or more over 200 trades, uneven wins
  0.5     1.1%
  1.5     1.0%
  3       2.0%
  10      8.4%
Uneven wins and losses: 1.5 or more
  100     7.6%
  200     2.2%
A real profit factor of 1.2 shows 1.2 or more, uneven wins
  512    49.5%
A real profit factor of 1.5 shows 2.0 or more, uneven wins
  100    11.2%
A real profit factor of 1.5 shows a loss, uneven wins
  30     20.6%
  50     13.8%
  100     5.8%
  200     1.3%
  500    <0.1%
Synthetic example, median of 1000 repeats: first half, second half, after costs
  lucky    1.56    0.99    0.91
  real    1.48    1.48    1.36
```

In the first tables, the columns are profit factors of 1.2, 1.5 and 2.0 or more.

## The model

Unless a heading in the output says otherwise:

- Trades are independent, every loss is 1R and the average win is 1.5R. The win rate makes the true profit factor exactly 1.
- **Equal wins:** every win is 1.5R. **Uneven wins:** win sizes follow an exponential distribution with the same average.
- A sample without a losing trade counts as reaching every level.

Real trades are often not independent, and then luck can do more than these tables show.

The guide [What Is a Good Profit Factor](https://autotradekit.com/guides/what-is-a-good-profit-factor/) uses these tables.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
