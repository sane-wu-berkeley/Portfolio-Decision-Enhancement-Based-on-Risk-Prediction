# TA follow-up: separate robustness results

**Status:** Completed exploratory robustness experiments for the 10-industry universe. The original five-day main results were not overwritten or retuned. Historical blocks reuse previously inspected years; all 2015–2026 comparisons are also exploratory because that period had been inspected previously.

## Training-window checks

The current main model already refits monthly. The checks below ask whether its five-year lookback is sensitive to historical period or training-window length.

| 3+1+1 historical block | Validation-selected Ridge alpha | Scored-year trailing MAE | Scored-year Ridge MAE | Paired Ridge minus trailing MAE, 95% interval |
|---|---:|---:|---:|---:|
| 2000-2004 | 1000 | 0.286% | 0.218% | -0.068 [-0.081, -0.056] pp |
| 2005-2009 | 1 | 0.507% | 0.431% | -0.076 [-0.111, -0.041] pp |
| 2010-2014 | 1000 | 0.310% | 0.247% | -0.064 [-0.084, -0.043] pp |

Each block selected its penalty in the fourth year and scored the fifth. The varying selected penalties caution against claiming a stable historical tuning parameter. The blocks are a diagnostic, not a selection pool.

| Monthly training lookback | Pre-2015 selected alpha | 2015–2026 Ridge MAE | Paired MAE versus 5-year Ridge, 95% interval |
|---|---:|---:|---:|
| 3 years | 1000 | 0.375% | +0.000 [-0.004, +0.005] pp |
| 5 years | 10 | 0.375% | reference |
| 10 years | 1 | 0.369% | -0.006 [-0.015, +0.001] pp |

The first window comparison changes both lookback and its pre-2015-selected penalty; it measures each selected pipeline. The next holds the five-year selected alpha fixed at 10, isolating lookback length on the same dates.

| Lookback, alpha fixed at 10 | 2015–2026 Ridge MAE | Paired MAE versus five-year Ridge, 95% interval |
|---|---:|---:|
| 3 years | 0.376% | +0.002 [-0.002, +0.006] pp |
| 5 years | 0.375% | reference |
| 10 years | 0.369% | -0.006 [-0.015, +0.001] pp |

Shorter is not automatically better.

## Separate forecast/holding-horizon experiment

Five days is a weekly *operating assumption*: the forecast covers the five returns actually earned by the five-day holding rule after next-close execution. It was not empirically selected as optimal. The experiment below asks whether conclusions change when forecast target and holding rule change together. Raw MAE cannot rank horizons because their target distributions differ; the skill column compares Ridge with its matching-horizon trailing-risk baseline.

| Holding horizon | Validation alpha | Trailing MAE | Ridge MAE | MAE reduction | Paired difference, 95% interval |
|---|---:|---:|---:|---:|---:|
| 1 day | 1000 | 0.796% | 0.594% | 25.3% | -0.201 [-0.218, -0.185] pp |
| 2 days | 100 | 0.632% | 0.481% | 23.9% | -0.151 [-0.168, -0.130] pp |
| 5 days | 10 | 0.471% | 0.375% | 20.4% | -0.096 [-0.115, -0.072] pp |
| 10 days | 1 | 0.404% | 0.331% | 18.1% | -0.073 [-0.094, -0.052] pp |
| 15 days | 1 | 0.382% | 0.327% | 14.5% | -0.055 [-0.079, -0.034] pp |
| 20 days | 1 | 0.373% | 0.311% | 16.8% | -0.063 [-0.100, -0.034] pp |
| 30 days (post-hoc) | 100 | 0.366% | 0.313% | 14.4% | -0.053 [-0.091, -0.020] pp |

For the one-day target, 0.44% of trailing one-day risk predictions are exactly zero in the rounded source data. Two-day values can also be very small. QLIKE is undefined at zero and highly sensitive to an arbitrary floor (one-day trailing QLIKE 389944.4 at 1e-6 versus 10.0 at 0.001); therefore **short-horizon QLIKE is not used to rank horizons**. MAE remains the primary forecast score.

All decision policies use the same calendar interval, 2015-01-02 through 2026-09-15, 10 bp per unit L1 turnover, a 15% asset cap for nominal CVaR, 95% CVaR in the optimization, and 500 completed joint return scenarios. Trades execute at the next close; the previous holdings earn the intervening return. Risk is evaluated using common 20-trading-day net-wealth intervals.

| Horizon | Policy | Terminal wealth | Max drawdown | 20-day CVaR loss | Annual L1 turnover |
|---|---|---:|---:|---:|---:|
| 1 | equal | 3.693 | -36.8% | 9.85% | 1.54 |
| 1 | nominal trailing | 0.814 | -50.1% | 10.66% | 122.43 |
| 1 | nominal ridge | 2.805 | -35.6% | 9.64% | 6.74 |
| 2 | equal | 3.714 | -36.8% | 9.84% | 1.11 |
| 2 | nominal trailing | 1.701 | -37.3% | 10.38% | 56.82 |
| 2 | nominal ridge | 3.409 | -35.7% | 9.18% | 4.84 |
| 5 | equal | 3.753 | -36.7% | 9.82% | 0.72 |
| 5 | nominal trailing | 2.982 | -34.0% | 9.28% | 20.88 |
| 5 | nominal ridge | 3.395 | -33.9% | 9.12% | 3.86 |
| 10 | equal | 3.778 | -36.6% | 9.79% | 0.52 |
| 10 | nominal trailing | 3.447 | -33.7% | 9.35% | 8.99 |
| 10 | nominal ridge | 3.321 | -33.3% | 8.87% | 2.72 |
| 15 | equal | 3.783 | -36.6% | 9.83% | 0.42 |
| 15 | nominal trailing | 3.282 | -32.3% | 9.02% | 5.49 |
| 15 | nominal ridge | 3.395 | -32.3% | 9.05% | 2.11 |
| 20 | equal | 3.778 | -36.6% | 9.82% | 0.37 |
| 20 | nominal trailing | 3.732 | -34.3% | 9.27% | 3.99 |
| 20 | nominal ridge | 3.968 | -31.0% | 8.94% | 1.97 |
| 30 | equal | 3.822 | -36.3% | 9.83% | 0.31 |
| 30 | nominal trailing | 3.486 | -32.4% | 8.84% | 2.29 |
| 30 | nominal ridge | 4.272 | -32.7% | 8.87% | 1.67 |

The paired annualized log-growth difference for Ridge versus equal weights is +0.42 percentage points at 20 days (95% interval [-1.92, +2.78]) and +0.95 at 30 days (interval [-1.42, +3.30]); both intervals include zero.

Paired 60-trading-day block intervals for daily log-growth differences and paired 20-day CVaR differences are in `paired_intervals_and_diagnostics.json`. These intervals quantify sampling variation only; they do not repair repeated inspection or assumptions in the synthetic backtest. The 30-day check was added after the first four horizon results had been viewed and is post-hoc exploratory. A higher-wealth longer-horizon policy must not be presented as a newly validated best horizon. Its lower trading frequency is part of the policy change, not a forecast-only effect.

## Interpretation and limits

The block test finds Ridge gains against the trailing-risk baseline in three earlier periods. The common-date check does not support the TA concern as a claim that *shorter is necessarily better*: ten years has the lowest exploratory pooled Ridge MAE of the tested windows, though the paired interval determines how much weight to place on that difference. This is consistent with a variance-versus-adaptation trade-off.

Five days remains defensible as a weekly decision cadence that matches the forecasted exposure. The horizon experiment shows that conclusions depend on the mandate: daily rebalancing is costly under the assumed 10 bp cost, while twenty-day rebalancing can alter both turnover and risk response. Neither the raw improvement at longer horizons nor this already-inspected test period establishes an optimal horizon. Different horizon-specific scenarios and settings mean these numbers are a separate experiment and must not be spliced into the original main table.

The French industry portfolios are research constructs; execution prices and costs are assumed. The one-day series has rounding-induced zeros. No claim of live profitability is made.

## Reproduction

From the project root, run `run_robustness.py select`, `run_robustness.py evaluate`, `decision_horizons.py`, and `summarize.py` in this folder using the project `.venv/bin/python`. The selection stage reads only the pre-2015 restricted files; the evaluation stage reads the frozen selection and full dataset. Audit JSON files record every monthly fit's latest feature and label-exit date; the completed audit found 0 violations among 1,867 logged fits.

Sources: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); [Corsi (2009)](https://doi.org/10.1093/jjfinec/nbp001) for multi-horizon volatility modeling.
