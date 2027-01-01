# Backtest error rates

How often does a search find a rule with a positive mean? The experiment plants known weekly means in 100 correlated series, selects winners and counts three outcomes. All returns are simulated. No market prices, credentials or online services are used.

## Article run (32,768 searches per setting)

Use Python 3.12, NumPy 1.26.4 and SciPy 1.11.4. Run these commands from this directory on Linux. The full simulation is CPU-intensive. Change `--jobs 3` to `--jobs 1` to use a single worker. This does not change the random seeds.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==1.26.4 scipy==1.11.4
```

Use a fresh output directory. Stop if any command fails.

```sh
python3 -B -m unittest discover tests
mkdir article
python3 calibrate.py > article/cutoff.csv
python3 study.py article --jobs 3
python3 boundaries.py article
python3 compare.py article
python3 independent.py article
(cd article && sha256sum -c ../SHA256SUMS)
```

The manifest covers 13 generated CSV files. If a hash differs, check the library versions and inspect the underlying numbers. Floating-point results can differ across platforms.

**Check the headline result.** In `article/rates.csv`, filter to `model=iid, years=6, A=1, k=1, method=split`. The 32,768 searches gave 8,342 correct approvals (25.46%), 846 false approvals and 23,580 rejections. Among the 9,188 approved picks, 90.79% had the planted edge. The percentages use different denominators.

Freeze the first output before computing the others. With 131,072 independent all-noise panels, take order statistic 124,519 of the maximum of 100 one-sided T values. The two surrounding ranks come from binomial quantiles for a pointwise 95% interval. For 312 Gaussian weeks, project on the constant direction and the centered common factor. The remaining 310 squared independent normal coordinates sum to a chi-square draw. This generates the exact null law without storing full paths. The common scale cancels in T.

**Whole history, simulated cutoff** (sim) selects and tests the highest T over all 312 weeks. Use strict exceedance. This calibration assumes independent normal weeks and correlation 0.5. The lower and upper rows vary the cutoff over its interval. The matched row forces as many null passes as split on the same evaluation panels. It is descriptive. Other intervals condition on the frozen cutoff.

- study.py uses PCG64 keys [76001, model, weeks, batch] with 512 batches of 64. The independent-week grid covers 2 through 10 years in quarter-year steps. Round each cumulative quarter boundary down to whole weeks. Both forward methods test the last two blocks. Long checks use [76002, model].
- history.csv marks every hit interval containing 50% or 80%. thresholds.csv gives the first sampled scaled ratio reaching each target. Neither adjusts for searching the grid.
- compare.py replays the same six-year draws for comparison.csv, contrasts.csv, means.csv, attribution.csv and diagnostics.csv. The means include rejected picks, grouped by the first winner's true label. The tighter split uses the observed Bonferroni null rate. Both this diagnostic and matching reuse observations.
- independent.py draws direct time-major panels with seed 86001 and places active columns last. independent.csv compares all three outcome frequencies for split, bonf and sim against the main counts.

## Find each article table

Read the generated files under `article/`. For the baseline use iid, six years, A=1 and k=1. The all-noise control uses A=0 and k=0. Multiply shares by 100 before rounding.

|Table in reading order|Source|
|---|---|
|Same pick, different weeks|attribution.csv, k=1, pass and SR for train, persistent, persistent_net, decay and decay_net. See diagnostics.csv for repeat_given_pass and means.csv for the two labels.|
|What a pass tells you|rates.csv, hit, false and reject at baseline, then false in the control. See bins.csv for the distribution chart.|
|Pick and test windows|experiment.py, decide and nw. See cutoff.csv for the additional simulated threshold.|
|Variants with an edge|comparison.csv, split, bonf and sim. Use false for k=0 and hit otherwise. contrasts.csv gives sim minus split on paired searches.|
|Total history|thresholds.csv, split, estimate at even years. See history.csv for individual points and intervals.|
|Correlation with the week before|rates.csv, six years, control, split and hac, models ar-.4, ar-.1, iid, ar+.1 and ar+.4.|

## Experiment

One weekly percentage point of marginal volatility, zero benchmark and costs. For each week draw a shared normal F and independent normals E. Use (F + E) / √2 for correlation 0.5. Add A / √52 to the first k series after generating noise. A is a scaled weekly ratio, which differs from the ratio on annual sums under dependence. AR models use stationary unit variance. The GARCH model updates shared variance with 0.0126 + 0.1022 h F² + 0.8852 h. Other stresses replace normal inputs with standardized Student draws (five degrees of freedom) or vary the scale in 13-week blocks. Model order and deterministic PCG64 seed keys are in experiment.py.

Each search ranks by mean divided by sample standard deviation. Unless specified otherwise use a one-sided 5% t threshold for positive mean.

|Method|Decision|
|---|---|
|Whole history (full)|Rank and test on the same weeks. This deliberately ignores selection.|
|Hold-out (split)|Rank in the first half and test that winner in the second.|
|Walk-forward (walk)|Rank on quarters 1–2 for quarter 3, then 2–3 for quarter 4. Pool the forward returns and credit the last pick.|
|Bonferroni (bonf)|Use the full sample with probability threshold .05/100.|
|Deflated Sharpe (dsr)|Use the deflated Sharpe probability above .95 with 50.5 effective trials and sample dispersion of all ratios.|
|Hold-out adjusted (hac)|Apply a Bartlett variance estimate with eight lags to the split test. Keep its t cutoff.|

- rates.csv has hits, approvals of inactive rules (false), rejections and hits conditional on approval (precision, blank if undefined).
- pairs.csv compares two rules on shared panels. Subtract opposite endpoints of exact 97.5% binomial intervals on the two discordant events to obtain conservative pointwise 95% limits.
- bins.csv groups annualized training and test ratios by the training winner's label, including rejections. Six years, independent weeks, one active rule with A=1. Bins include the lower edge.
- long.csv checks the scaled ratio and standard deviation at A=1 on a separate long draw per model.
- thresholds.csv gives the first sampled A reaching 50% or 80% hits for one active rule under independent normal weeks. Possible and supported crossings use the upper and lower pointwise limits. These are descriptive sensitivity checks.

The methods have different false approval rates. Dependence can invalidate the t reference. Neither HAC nor the approximate trial count guarantees a target error rate. There is no simulation of fills, repeated human tuning or future performance.

Methods draw on [deflated Sharpe](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf), [Bartlett-weighted covariance](https://www.nber.org/papers/t0055) and the [arch GARCH example](https://arch.readthedocs.io/en/latest/univariate/univariate_volatility_modeling.html). See CITATION.cff. Code is under the repository MIT license.
