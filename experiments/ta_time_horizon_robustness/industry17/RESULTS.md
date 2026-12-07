# TA follow-up: separate robustness results

**Status:** Completed exploratory robustness experiments for industry17 (17 assets). The original five-day main results were not overwritten or retuned. Historical blocks reuse previously inspected years; all 2015–2026 comparisons are also exploratory because that period had been inspected previously.

## Training-window checks

The current main model already refits monthly. The checks below ask whether its five-year lookback is sensitive to historical period or training-window length.

| 3+1+1 historical block | Validation-selected Ridge alpha | Scored-year trailing MAE | Scored-year Ridge MAE | Paired Ridge minus trailing MAE, 95% interval |
|---|---:|---:|---:|---:|
| 2000-2004 | 1000 | 0.321% | 0.249% | -0.071 [-0.089, -0.055] pp |
| 2005-2009 | 1 | 0.582% | 0.494% | -0.088 [-0.133, -0.042] pp |
| 2010-2014 | 1000 | 0.337% | 0.266% | -0.070 [-0.091, -0.050] pp |

Each block selected its penalty in the fourth year and scored the fifth. The varying selected penalties caution against claiming a stable historical tuning parameter. The blocks are a diagnostic, not a selection pool.

| Monthly training lookback | Pre-2015 selected alpha | 2015–2026 Ridge MAE | Paired MAE versus 5-year Ridge, 95% interval |
|---|---:|---:|---:|
| 3 years | 100 | 0.410% | +0.008 [+0.000, +0.019] pp |
| 5 years | 10 | 0.402% | reference |
| 10 years | 1 | 0.404% | +0.002 [-0.003, +0.008] pp |

The first window comparison changes both lookback and its pre-2015-selected penalty; it measures each selected pipeline. The next holds the five-year selected alpha fixed at 10, isolating lookback length on the same dates.

| Lookback, alpha fixed at 10 | 2015–2026 Ridge MAE | Paired MAE versus five-year Ridge, 95% interval |
|---|---:|---:|
| 3 years | 0.412% | +0.010 [+0.001, +0.025] pp |
| 5 years | 0.402% | reference |
| 10 years | 0.404% | +0.002 [-0.003, +0.008] pp |

Shorter is not automatically better.

## Separate forecast/holding-horizon experiment

Five days is a weekly *operating assumption*: the forecast covers the five returns actually earned by the five-day holding rule after next-close execution. It was not empirically selected as optimal. The experiment below asks whether conclusions change when forecast target and holding rule change together. Raw MAE cannot rank horizons because their target distributions differ; the skill column compares Ridge with its matching-horizon trailing-risk baseline.

| Holding horizon | Validation alpha | Trailing MAE | Ridge MAE | MAE reduction | Paired difference, 95% interval |
|---|---:|---:|---:|---:|---:|
| 1 day | 1000 | 0.885% | 0.659% | 25.6% | -0.227 [-0.244, -0.209] pp |
| 2 days | 100 | 0.710% | 0.530% | 25.3% | -0.180 [-0.195, -0.162] pp |
| 5 days | 10 | 0.524% | 0.402% | 23.3% | -0.122 [-0.138, -0.106] pp |
| 10 days | 1 | 0.444% | 0.347% | 21.7% | -0.096 [-0.122, -0.075] pp |
| 15 days | 100 | 0.414% | 0.341% | 17.7% | -0.073 [-0.098, -0.052] pp |
| 20 days | 100 | 0.401% | 0.321% | 20.1% | -0.081 [-0.121, -0.048] pp |
| 30 days (post-hoc) | 1000 | 0.392% | 0.319% | 18.7% | -0.073 [-0.117, -0.038] pp |

For the one-day target, 0.41% of trailing one-day risk predictions are exactly zero in the rounded source data. Two-day values can also be very small. QLIKE is undefined at zero and highly sensitive to an arbitrary floor (one-day trailing QLIKE 557333.4 at 1e-6 versus 12.1 at 0.001); therefore **short-horizon QLIKE is not used to rank horizons**. MAE remains the primary forecast score.

All decision policies use the same calendar interval, 2015-01-02 through 2026-09-15, 10 bp per unit L1 turnover, a 15% asset cap for nominal CVaR, 95% CVaR in the optimization, and 500 completed joint return scenarios. Trades execute at the next close; the previous holdings earn the intervening return. Risk is evaluated using common 20-trading-day net-wealth intervals.

| Horizon | Policy | Terminal wealth | Max drawdown | 20-day CVaR loss | Annual L1 turnover |
|---|---|---:|---:|---:|---:|
| 1 | equal | 3.740 | -38.7% | 11.18% | 1.69 |
| 1 | nominal trailing | 0.220 | -78.7% | 12.18% | 242.72 |
| 1 | nominal ridge | 2.887 | -34.4% | 10.24% | 9.56 |
| 2 | equal | 3.765 | -38.7% | 11.18% | 1.21 |
| 2 | nominal trailing | 0.909 | -46.2% | 12.12% | 114.59 |
| 2 | nominal ridge | 3.457 | -35.1% | 9.46% | 7.86 |
| 5 | equal | 3.792 | -38.7% | 11.16% | 0.78 |
| 5 | nominal trailing | 2.377 | -35.8% | 10.32% | 38.81 |
| 5 | nominal ridge | 3.275 | -33.9% | 9.65% | 5.98 |
| 10 | equal | 3.797 | -38.6% | 11.15% | 0.55 |
| 10 | nominal trailing | 2.766 | -36.6% | 10.33% | 15.72 |
| 10 | nominal ridge | 2.973 | -33.0% | 9.34% | 3.72 |
| 15 | equal | 3.801 | -38.6% | 11.16% | 0.45 |
| 15 | nominal trailing | 3.193 | -32.4% | 9.50% | 8.60 |
| 15 | nominal ridge | 3.849 | -32.5% | 9.25% | 2.97 |
| 20 | equal | 3.800 | -38.5% | 11.17% | 0.40 |
| 20 | nominal trailing | 3.838 | -33.1% | 9.26% | 5.59 |
| 20 | nominal ridge | 4.484 | -31.4% | 9.13% | 2.54 |
| 30 | equal | 3.829 | -38.4% | 11.16% | 0.33 |
| 30 | nominal trailing | 3.680 | -31.3% | 9.11% | 3.34 |
| 30 | nominal ridge | 4.336 | -31.4% | 8.86% | 1.80 |

The paired annualized log-growth difference for Ridge versus equal weights is +1.42 percentage points at 20 days (95% interval [-2.00, +4.91]) and +1.07 at 30 days (interval [-2.54, +4.93]). Interpret each interval on its own; 30 days was added post hoc.

Paired 60-trading-day block intervals for daily log-growth differences and paired 20-day CVaR differences are in `paired_intervals_and_diagnostics.json`. These intervals quantify sampling variation only; they do not repair repeated inspection or assumptions in the synthetic backtest. The 30-day check was added after the first four horizon results had been viewed and is post-hoc exploratory. A higher-wealth longer-horizon policy must not be presented as a newly validated best horizon. Its lower trading frequency is part of the policy change, not a forecast-only effect.

## Interpretation and limits

The block test finds Ridge gains against the trailing-risk baseline in three earlier periods. The common-date check does not support the TA concern as a claim that *shorter is necessarily better*: the lowest exploratory pooled Ridge MAE among the selected-window pipelines occurs at 5 years, but paired intervals determine how much weight to place on that difference. This is consistent with a variance-versus-adaptation trade-off.

Five days remains defensible as a weekly decision cadence that matches the forecasted exposure. The horizon experiment shows that conclusions depend on the mandate: daily rebalancing is costly under the assumed 10 bp cost, while twenty-day rebalancing can alter both turnover and risk response. Neither the raw improvement at longer horizons nor this already-inspected test period establishes an optimal horizon. Different horizon-specific scenarios and settings mean these numbers are a separate experiment and must not be spliced into the original main table.

The French industry portfolios are research constructs; execution prices and costs are assumed. The one-day series has rounding-induced zeros. In mixed universes, the 1Y and 10Y Treasury returns are duration approximations, while gold uses a price series; pooled MAE includes assets with very different risk levels and should not be compared directly with equity-only MAE. No claim of live profitability is made.

## Reproduction

From the project root, run the four scripts in the parent folder with `--universe industry17`: `run_robustness.py select`, `run_robustness.py evaluate`, `decision_horizons.py`, and `summarize.py`, using the project `.venv/bin/python`. The selection stage reads only the pre-2015 restricted files; the evaluation stage reads the frozen selection and full dataset. Audit JSON files record every monthly fit's latest feature and label-exit date.

Sources: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); [Corsi (2009)](https://doi.org/10.1093/jjfinec/nbp001) for multi-horizon volatility modeling.
