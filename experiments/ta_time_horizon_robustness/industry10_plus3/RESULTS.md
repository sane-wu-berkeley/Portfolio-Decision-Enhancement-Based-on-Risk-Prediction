# TA follow-up: separate robustness results

**Status:** Completed exploratory robustness experiments for industry10_plus3 (13 assets). The original five-day main results were not overwritten or retuned. Historical blocks reuse previously inspected years; all 2015–2026 comparisons are also exploratory because that period had been inspected previously.

## Training-window checks

The current main model already refits monthly. The checks below ask whether its five-year lookback is sensitive to historical period or training-window length.

| 3+1+1 historical block | Validation-selected Ridge alpha | Scored-year trailing MAE | Scored-year Ridge MAE | Paired Ridge minus trailing MAE, 95% interval |
|---|---:|---:|---:|---:|
| 2000-2004 | 1000 | 0.260% | 0.197% | -0.063 [-0.074, -0.053] pp |
| 2005-2009 | 100 | 0.450% | 0.361% | -0.089 [-0.115, -0.062] pp |
| 2010-2014 | 1000 | 0.273% | 0.213% | -0.060 [-0.077, -0.043] pp |

Each block selected its penalty in the fourth year and scored the fifth. The varying selected penalties caution against claiming a stable historical tuning parameter. The blocks are a diagnostic, not a selection pool.

| Monthly training lookback | Pre-2015 selected alpha | 2015–2026 Ridge MAE | Paired MAE versus 5-year Ridge, 95% interval |
|---|---:|---:|---:|
| 3 years | 100 | 0.318% | +0.001 [-0.002, +0.003] pp |
| 5 years | 100 | 0.317% | reference |
| 10 years | 1 | 0.311% | -0.006 [-0.020, +0.002] pp |

The first window comparison changes both lookback and its pre-2015-selected penalty; it measures each selected pipeline. The next holds the five-year selected alpha fixed at 100, isolating lookback length on the same dates.

| Lookback, alpha fixed at 100 | 2015–2026 Ridge MAE | Paired MAE versus five-year Ridge, 95% interval |
|---|---:|---:|
| 3 years | 0.318% | +0.001 [-0.002, +0.003] pp |
| 5 years | 0.317% | reference |
| 10 years | 0.311% | -0.006 [-0.019, +0.001] pp |

Shorter is not automatically better.

## Separate forecast/holding-horizon experiment

Five days is a weekly *operating assumption*: the forecast covers the five returns actually earned by the five-day holding rule after next-close execution. It was not empirically selected as optimal. The experiment below asks whether conclusions change when forecast target and holding rule change together. Raw MAE cannot rank horizons because their target distributions differ; the skill column compares Ridge with its matching-horizon trailing-risk baseline.

| Holding horizon | Validation alpha | Trailing MAE | Ridge MAE | MAE reduction | Paired difference, 95% interval |
|---|---:|---:|---:|---:|---:|
| 1 day | 1000 | 0.685% | 0.511% | 25.4% | -0.174 [-0.187, -0.161] pp |
| 2 days | 100 | 0.545% | 0.413% | 24.3% | -0.132 [-0.145, -0.117] pp |
| 5 days | 100 | 0.404% | 0.317% | 21.4% | -0.087 [-0.100, -0.070] pp |
| 10 days | 1 | 0.344% | 0.280% | 18.7% | -0.064 [-0.081, -0.048] pp |
| 15 days | 10 | 0.323% | 0.273% | 15.6% | -0.051 [-0.069, -0.034] pp |
| 20 days | 10 | 0.315% | 0.261% | 17.2% | -0.054 [-0.084, -0.031] pp |
| 30 days (post-hoc) | 1000 | 0.309% | 0.261% | 15.3% | -0.047 [-0.080, -0.021] pp |

The mixed-universe pooled forecast score combines equities with lower-risk added assets. The following five-day scores separate those groups:

| Asset group | Trailing MAE | Ridge MAE |
|---|---:|---:|
| equities | 0.471% | 0.369% |
| added assets | 0.180% | 0.144% |

For the one-day target, 0.54% of trailing one-day risk predictions are exactly zero in the rounded source data. Two-day values can also be very small. QLIKE is undefined at zero and highly sensitive to an arbitrary floor (one-day trailing QLIKE 538483.3 at 1e-6 versus 6.8 at 0.001); therefore **short-horizon QLIKE is not used to rank horizons**. MAE remains the primary forecast score.

All decision policies use the same calendar interval, 2015-01-02 through 2026-09-15, 10 bp per unit L1 turnover, a 15% asset cap for nominal CVaR, 95% CVaR in the optimization, and 500 completed joint return scenarios. Trades execute at the next close; the previous holdings earn the intervening return. Risk is evaluated using common 20-trading-day net-wealth intervals.

| Horizon | Policy | Terminal wealth | Max drawdown | 20-day CVaR loss | Annual L1 turnover |
|---|---|---:|---:|---:|---:|
| 1 | equal | 3.209 | -29.2% | 7.31% | 1.62 |
| 1 | nominal trailing | 0.388 | -63.7% | 6.94% | 165.01 |
| 1 | nominal ridge | 2.076 | -19.5% | 5.20% | 10.11 |
| 2 | equal | 3.216 | -29.3% | 7.32% | 1.15 |
| 2 | nominal trailing | 1.007 | -33.5% | 6.32% | 74.98 |
| 2 | nominal ridge | 2.326 | -20.5% | 4.88% | 7.30 |
| 5 | equal | 3.260 | -29.1% | 7.26% | 0.75 |
| 5 | nominal trailing | 2.150 | -22.3% | 5.30% | 24.56 |
| 5 | nominal ridge | 2.369 | -19.7% | 4.84% | 5.18 |
| 10 | equal | 3.278 | -28.9% | 7.23% | 0.54 |
| 10 | nominal trailing | 2.112 | -19.2% | 5.25% | 10.59 |
| 10 | nominal ridge | 2.234 | -17.4% | 4.70% | 3.53 |
| 15 | equal | 3.286 | -28.5% | 7.23% | 0.43 |
| 15 | nominal trailing | 2.333 | -18.4% | 5.19% | 6.52 |
| 15 | nominal ridge | 2.429 | -20.0% | 5.13% | 2.95 |
| 20 | equal | 3.264 | -28.6% | 7.28% | 0.38 |
| 20 | nominal trailing | 2.614 | -17.9% | 5.14% | 4.26 |
| 20 | nominal ridge | 2.796 | -17.6% | 5.03% | 2.29 |
| 30 | equal | 3.304 | -27.7% | 7.21% | 0.31 |
| 30 | nominal trailing | 2.771 | -16.8% | 4.83% | 2.47 |
| 30 | nominal ridge | 2.789 | -17.5% | 4.96% | 1.66 |

The paired annualized log-growth difference for Ridge versus equal weights is -1.33 percentage points at 20 days (95% interval [-4.33, +1.87]) and -1.45 at 30 days (interval [-4.82, +1.99]). Interpret each interval on its own; 30 days was added post hoc.

Paired 60-trading-day block intervals for daily log-growth differences and paired 20-day CVaR differences are in `paired_intervals_and_diagnostics.json`. These intervals quantify sampling variation only; they do not repair repeated inspection or assumptions in the synthetic backtest. The 30-day check was added after the first four horizon results had been viewed and is post-hoc exploratory. A higher-wealth longer-horizon policy must not be presented as a newly validated best horizon. Its lower trading frequency is part of the policy change, not a forecast-only effect.

## Interpretation and limits

The block test finds Ridge gains against the trailing-risk baseline in three earlier periods. The common-date check does not support the TA concern as a claim that *shorter is necessarily better*: the lowest exploratory pooled Ridge MAE among the selected-window pipelines occurs at 10 years, but paired intervals determine how much weight to place on that difference. This is consistent with a variance-versus-adaptation trade-off.

Five days remains defensible as a weekly decision cadence that matches the forecasted exposure. The horizon experiment shows that conclusions depend on the mandate: daily rebalancing is costly under the assumed 10 bp cost, while twenty-day rebalancing can alter both turnover and risk response. Neither the raw improvement at longer horizons nor this already-inspected test period establishes an optimal horizon. Different horizon-specific scenarios and settings mean these numbers are a separate experiment and must not be spliced into the original main table.

The French industry portfolios are research constructs; execution prices and costs are assumed. The one-day series has rounding-induced zeros. In mixed universes, the 1Y and 10Y Treasury returns are duration approximations, while gold uses a price series; pooled MAE includes assets with very different risk levels and should not be compared directly with equity-only MAE. No claim of live profitability is made.

## Reproduction

From the project root, run the four scripts in the parent folder with `--universe industry10_plus3`: `run_robustness.py select`, `run_robustness.py evaluate`, `decision_horizons.py`, and `summarize.py`, using the project `.venv/bin/python`. The selection stage reads only the pre-2015 restricted files; the evaluation stage reads the frozen selection and full dataset. Audit JSON files record every monthly fit's latest feature and label-exit date.

Sources: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); [Corsi (2009)](https://doi.org/10.1093/jjfinec/nbp001) for multi-horizon volatility modeling.
