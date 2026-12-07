# 17-industry experiment with 20% per-industry cap

**Status:** separate universe replication of the 10-industry clean rerun. The 2015-2026 results are exploratory because the later period had been inspected in the earlier 10-industry project; 2026 ends September 30.

## Data and isolation

Official Kenneth French 17-industry value-weighted daily returns and the matching 202609 daily risk-free archive provide 6,726 dates from 2000-01-03 to 2026-09-30. The VIX snapshot and 2000-2014 selection CSVs are local to this experiment. No declared missing codes occur in the study range. The selection script opens only the restricted 2000-2014 inputs; monthly fit and evaluation ranges are recorded in `LEAKAGE_AUDIT.log`.

## Frozen choices

Ridge alpha 10.0; LASSO alpha 0.03; PCA components 3; K-means K 3; DRO radius 0.00025; per-industry weight cap 20%; requested cluster cap 40%. LASSO and K use training-only selection; Ridge, PCA, and radius use 2010-2014 validation. Nonlinear settings are inherited from the earlier pilot.

## Forecast results

MAE is a percentage of daily five-day RMS volatility; QLIKE is unitless. Lower is better.

| Model | 2015-2026 MAE | QLIKE | 2015-2025 MAE | 2026 MAE |
|---|---:|---:|---:|---:|
| trailing_5d | 0.524% | -7.132 | 0.522% | 0.567% |
| ridge | 0.402% | -7.665 | 0.402% | 0.412% |
| gradient_boosting | 0.441% | -7.533 | 0.442% | 0.428% |
| mlp | 0.412% | -7.588 | 0.413% | 0.408% |
| lasso | 0.413% | -7.630 | 0.412% | 0.425% |
| pca3 | 0.402% | -7.661 | 0.400% | 0.427% |

## Portfolio results at 10 bp

Terminal wealth starts at 1. CVaR is worst-5% five-day net loss; turnover is mean L1 weight change. The combined path does not reset at 2026.

| Policy | Combined wealth | CVaR | Turnover | 2015-2025 wealth | 2026 wealth |
|---|---:|---:|---:|---:|---:|
| equal | 3.844 | 6.698% | 0.015 | 3.637 | 1.040 |
| nominal_trailing | 2.103 | 5.797% | 0.892 | 1.989 | 1.054 |
| nominal_ridge | 3.428 | 5.527% | 0.140 | 3.317 | 1.027 |
| dro_ridge | 3.346 | 5.549% | 0.132 | 3.240 | 1.029 |
| nominal_gradient_boosting | 2.914 | 5.687% | 0.252 | 2.836 | 1.026 |
| nominal_mlp | 3.499 | 5.646% | 0.170 | 3.351 | 1.028 |
| nominal_lasso | 3.350 | 5.530% | 0.182 | 3.269 | 1.019 |
| nominal_pca | 3.513 | 5.358% | 0.138 | 3.347 | 1.043 |
| group_nominal | 3.405 | 6.074% | 0.225 | 3.286 | 1.056 |
| group_dro | 3.387 | 6.068% | 0.217 | 3.273 | 1.051 |

## Cost sensitivity

Nominal and DRO policies are reoptimized at each assumed proportional cost.

| Cost | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |
|---|---:|---:|---:|---:|---:|
| 0 bp | 3.879 | 3.743 | 3.632 | 5.540% | 5.534% |
| 5 bp | 3.861 | 3.624 | 3.444 | 5.524% | 5.548% |
| 10 bp | 3.844 | 3.428 | 3.346 | 5.527% | 5.549% |
| 25 bp | 3.791 | 3.057 | 3.065 | 5.554% | 5.562% |

## Group-cap feasibility

The fixed 40% K-means cluster cap was feasible in every combined decision. Relaxations: 0/590; maximum effective cap: 40.0%. The 20% per-industry cap remained fixed. Group-policy performance remains exploratory.

## Comparison with 10 industries

The two files are alternative partitions of underlying stocks. MAE targets and portfolio opportunity sets differ; the per-industry cap is also 15% in the 10-industry run and 20% here. These values describe each full setup and do not isolate a causal effect of adding industries or changing the cap.

| Quantity | 10 industries | 17 industries |
|---|---:|---:|
| trailing_5d MAE | 0.471% | 0.524% |
| ridge MAE | 0.375% | 0.402% |
| lasso MAE | 0.365% | 0.413% |
| equal wealth | 3.761 | 3.844 |
| nominal_ridge wealth | 3.685 | 3.428 |
| dro_ridge wealth | 3.657 | 3.346 |

## Limits and reproduction

These industry portfolios are research constructs, not directly executable securities; costs are assumed. Forecast comparisons and decisions should be interpreted separately. Run `00_prepare_data.py`, then `01_fit_and_select.py`, `02_test_evaluate.py`, and `03_uncertainty_analysis.py` using the project virtual environment. The 10-industry comparison reads local reference snapshots in `data/`. Exact results, source hashes, selection grids, and monthly date ranges are stored alongside these scripts.
