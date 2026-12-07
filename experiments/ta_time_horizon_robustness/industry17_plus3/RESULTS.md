# TA follow-up: separate robustness results

**Status:** Completed exploratory robustness experiments for industry17_plus3 (20 assets). The original five-day main results were not overwritten or retuned. Historical blocks reuse previously inspected years; all 2015–2026 comparisons are also exploratory because that period had been inspected previously.

## Training-window checks

The current main model already refits monthly. The checks below ask whether its five-year lookback is sensitive to historical period or training-window length.

| 3+1+1 historical block | Validation-selected Ridge alpha | Scored-year trailing MAE | Scored-year Ridge MAE | Paired Ridge minus trailing MAE, 95% interval |
|---|---:|---:|---:|---:|
| 2000-2004 | 1000 | 0.299% | 0.230% | -0.069 [-0.083, -0.055] pp |
| 2005-2009 | 1 | 0.534% | 0.443% | -0.090 [-0.126, -0.053] pp |
| 2010-2014 | 1000 | 0.309% | 0.242% | -0.066 [-0.084, -0.049] pp |

Each block selected its penalty in the fourth year and scored the fifth. The varying selected penalties caution against claiming a stable historical tuning parameter. The blocks are a diagnostic, not a selection pool.

| Monthly training lookback | Pre-2015 selected alpha | 2015–2026 Ridge MAE | Paired MAE versus 5-year Ridge, 95% interval |
|---|---:|---:|---:|
| 3 years | 100 | 0.370% | +0.007 [+0.000, +0.018] pp |
| 5 years | 10 | 0.363% | reference |
| 10 years | 1 | 0.359% | -0.004 [-0.011, +0.001] pp |

The first window comparison changes both lookback and its pre-2015-selected penalty; it measures each selected pipeline. The next holds the five-year selected alpha fixed at 10, isolating lookback length on the same dates.

| Lookback, alpha fixed at 10 | 2015–2026 Ridge MAE | Paired MAE versus five-year Ridge, 95% interval |
|---|---:|---:|
| 3 years | 0.371% | +0.008 [+0.001, +0.019] pp |
| 5 years | 0.363% | reference |
| 10 years | 0.359% | -0.004 [-0.011, +0.001] pp |

Shorter is not automatically better.

## Separate forecast/holding-horizon experiment

Five days is a weekly *operating assumption*: the forecast covers the five returns actually earned by the five-day holding rule after next-close execution. It was not empirically selected as optimal. The experiment below asks whether conclusions change when forecast target and holding rule change together. Raw MAE cannot rank horizons because their target distributions differ; the skill column compares Ridge with its matching-horizon trailing-risk baseline.

| Holding horizon | Validation alpha | Trailing MAE | Ridge MAE | MAE reduction | Paired difference, 95% interval |
|---|---:|---:|---:|---:|---:|
| 1 day | 1000 | 0.800% | 0.596% | 25.5% | -0.204 [-0.219, -0.189] pp |
| 2 days | 100 | 0.641% | 0.480% | 25.2% | -0.161 [-0.176, -0.145] pp |
| 5 days | 10 | 0.473% | 0.363% | 23.2% | -0.109 [-0.123, -0.095] pp |
| 10 days | 1 | 0.399% | 0.314% | 21.2% | -0.084 [-0.105, -0.067] pp |
| 15 days | 100 | 0.372% | 0.304% | 18.2% | -0.068 [-0.089, -0.049] pp |
| 20 days | 100 | 0.359% | 0.288% | 19.8% | -0.071 [-0.107, -0.044] pp |
| 30 days (post-hoc) | 1000 | 0.351% | 0.290% | 17.5% | -0.061 [-0.095, -0.033] pp |

The mixed-universe pooled forecast score combines equities with lower-risk added assets. The following five-day scores separate those groups:

| Asset group | Trailing MAE | Ridge MAE |
|---|---:|---:|
| equities | 0.524% | 0.402% |
| added assets | 0.180% | 0.144% |

For the one-day target, 0.48% of trailing one-day risk predictions are exactly zero in the rounded source data. Two-day values can also be very small. QLIKE is undefined at zero and highly sensitive to an arbitrary floor (one-day trailing QLIKE 628775.3 at 1e-6 versus 9.8 at 0.001); therefore **short-horizon QLIKE is not used to rank horizons**. MAE remains the primary forecast score.

All decision policies use the same calendar interval, 2015-01-02 through 2026-09-15, 10 bp per unit L1 turnover, a 15% asset cap for nominal CVaR, 95% CVaR in the optimization, and 500 completed joint return scenarios. Trades execute at the next close; the previous holdings earn the intervening return. Risk is evaluated using common 20-trading-day net-wealth intervals.

| Horizon | Policy | Terminal wealth | Max drawdown | 20-day CVaR loss | Annual L1 turnover |
|---|---|---:|---:|---:|---:|
| 1 | equal | 3.428 | -33.7% | 9.34% | 1.76 |
| 1 | nominal trailing | 0.191 | -81.1% | 7.86% | 230.24 |
| 1 | nominal ridge | 2.140 | -20.0% | 5.55% | 11.23 |
| 2 | equal | 3.443 | -33.8% | 9.35% | 1.25 |
| 2 | nominal trailing | 0.750 | -41.4% | 7.66% | 103.64 |
| 2 | nominal ridge | 2.411 | -22.3% | 5.31% | 7.62 |
| 5 | equal | 3.480 | -33.6% | 9.31% | 0.81 |
| 5 | nominal trailing | 1.787 | -20.6% | 5.38% | 31.10 |
| 5 | nominal ridge | 2.422 | -19.3% | 5.64% | 4.99 |
| 10 | equal | 3.483 | -33.4% | 9.28% | 0.57 |
| 10 | nominal trailing | 1.904 | -20.5% | 5.70% | 12.43 |
| 10 | nominal ridge | 2.257 | -18.2% | 5.26% | 3.37 |
| 15 | equal | 3.491 | -33.2% | 9.27% | 0.47 |
| 15 | nominal trailing | 2.451 | -16.4% | 4.98% | 7.25 |
| 15 | nominal ridge | 2.643 | -15.4% | 4.87% | 2.69 |
| 20 | equal | 3.476 | -33.2% | 9.30% | 0.41 |
| 20 | nominal trailing | 2.479 | -19.9% | 5.68% | 5.06 |
| 20 | nominal ridge | 2.694 | -18.9% | 5.35% | 2.42 |
| 30 | equal | 3.508 | -32.5% | 9.24% | 0.34 |
| 30 | nominal trailing | 2.377 | -16.7% | 5.24% | 3.02 |
| 30 | nominal ridge | 2.555 | -16.7% | 5.06% | 1.96 |

The paired annualized log-growth difference for Ridge versus equal weights is -2.18 percentage points at 20 days (95% interval [-6.66, +2.65]) and -2.72 at 30 days (interval [-7.64, +2.52]). Interpret each interval on its own; 30 days was added post hoc.

Paired 60-trading-day block intervals for daily log-growth differences and paired 20-day CVaR differences are in `paired_intervals_and_diagnostics.json`. These intervals quantify sampling variation only; they do not repair repeated inspection or assumptions in the synthetic backtest. The 30-day check was added after the first four horizon results had been viewed and is post-hoc exploratory. A higher-wealth longer-horizon policy must not be presented as a newly validated best horizon. Its lower trading frequency is part of the policy change, not a forecast-only effect.

## Interpretation and limits

The block test finds Ridge gains against the trailing-risk baseline in three earlier periods. The common-date check does not support the TA concern as a claim that *shorter is necessarily better*: the lowest exploratory pooled Ridge MAE among the selected-window pipelines occurs at 10 years, but paired intervals determine how much weight to place on that difference. This is consistent with a variance-versus-adaptation trade-off.

Five days remains defensible as a weekly decision cadence that matches the forecasted exposure. The horizon experiment shows that conclusions depend on the mandate: daily rebalancing is costly under the assumed 10 bp cost, while twenty-day rebalancing can alter both turnover and risk response. Neither the raw improvement at longer horizons nor this already-inspected test period establishes an optimal horizon. Different horizon-specific scenarios and settings mean these numbers are a separate experiment and must not be spliced into the original main table.

The French industry portfolios are research constructs; execution prices and costs are assumed. The one-day series has rounding-induced zeros. In mixed universes, the 1Y and 10Y Treasury returns are duration approximations, while gold uses a price series; pooled MAE includes assets with very different risk levels and should not be compared directly with equity-only MAE. No claim of live profitability is made.

## Reproduction

From the project root, run the four scripts in the parent folder with `--universe industry17_plus3`: `run_robustness.py select`, `run_robustness.py evaluate`, `decision_horizons.py`, and `summarize.py`, using the project `.venv/bin/python`. The selection stage reads only the pre-2015 restricted files; the evaluation stage reads the frozen selection and full dataset. Audit JSON files record every monthly fit's latest feature and label-exit date.

Sources: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); [Corsi (2009)](https://doi.org/10.1093/jjfinec/nbp001) for multi-horizon volatility modeling.
