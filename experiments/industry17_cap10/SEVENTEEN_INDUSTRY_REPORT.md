# 17-industry experiment with 10% per-industry cap

**Status:** matched cap sensitivity against the 17-industry 20%-cap run. Every model choice, forecast, date, cost assumption, and DRO radius remains fixed; only the per-industry portfolio cap changes. The 2015-2026 results are exploratory; 2026 ends September 30.

## Data and isolation

Official Kenneth French 17-industry value-weighted daily returns and the matching 202609 daily risk-free archive provide 6,726 dates from 2000-01-03 to 2026-09-30. The VIX snapshot and 2000-2014 selection CSVs are local to this experiment. No declared missing codes occur in the study range. The 2000-2014 selection results and audit rows were copied from the 20%-cap experiment; the 141 monthly test refit audit rows and byte-identical saved forecasts were copied from that experiment. This sensitivity refits no forecast models.

## Frozen choices

Ridge alpha 10.0; LASSO alpha 0.03; PCA components 3; K-means K 3; DRO radius 0.00025; per-industry weight cap 10%; requested cluster cap 40%. LASSO and K were selected on training data; Ridge, PCA, and radius were selected on 2010-2014 validation in the 20%-cap experiment. No setting was reselected for 10%; the DRO radius therefore remains the value validated under the 20% cap. Nonlinear settings are inherited from the earlier pilot.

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
| nominal_trailing | 2.648 | 6.064% | 0.516 | 2.570 | 1.033 |
| nominal_ridge | 3.444 | 5.998% | 0.093 | 3.354 | 1.018 |
| dro_ridge | 3.392 | 6.004% | 0.092 | 3.311 | 1.019 |
| nominal_gradient_boosting | 3.427 | 5.958% | 0.152 | 3.381 | 1.002 |
| nominal_mlp | 3.493 | 6.060% | 0.109 | 3.388 | 1.025 |
| nominal_lasso | 3.136 | 6.007% | 0.115 | 3.053 | 1.019 |
| nominal_pca | 3.542 | 5.951% | 0.092 | 3.443 | 1.030 |
| group_nominal | 3.264 | 6.355% | 0.158 | 3.148 | 1.017 |
| group_dro | 3.272 | 6.372% | 0.156 | 3.151 | 1.019 |

## Cost sensitivity

Nominal and DRO policies are reoptimized at each assumed proportional cost.

| Cost | Equal wealth | Nominal Ridge wealth | DRO Ridge wealth | Nominal CVaR | DRO CVaR |
|---|---:|---:|---:|---:|---:|
| 0 bp | 3.879 | 3.649 | 3.622 | 5.991% | 5.992% |
| 5 bp | 3.861 | 3.512 | 3.509 | 6.006% | 5.995% |
| 10 bp | 3.844 | 3.444 | 3.392 | 5.998% | 6.004% |
| 25 bp | 3.791 | 3.208 | 3.191 | 6.027% | 6.022% |

## Group-cap feasibility

The requested 40% K-means cluster cap required relaxation and is therefore a variable-cap policy. Relaxations: 78/590; maximum effective cap: 50.0%. The 10% per-industry cap remained fixed. Group-policy performance remains exploratory.

## Comparison with 10 industries

The two files are alternative partitions of underlying stocks. MAE targets and portfolio opportunity sets differ; the per-industry cap is 10% in both runs, though the underlying assets differ. These values describe each full setup and do not isolate a causal effect of adding industries or changing the cap.

| Quantity | 10 industries | 17 industries |
|---|---:|---:|
| trailing_5d MAE | 0.471% | 0.524% |
| ridge MAE | 0.375% | 0.402% |
| lasso MAE | 0.365% | 0.413% |
| equal wealth | 3.761 | 3.844 |
| nominal_ridge wealth | 3.761 | 3.444 |
| dro_ridge wealth | 3.761 | 3.392 |

## Limits and reproduction

These industry portfolios are research constructs, not directly executable securities; costs are assumed. Forecast comparisons and decisions should be interpreted separately. The source data, validation forecasts, and selected model settings were copied from the 20%-cap experiment. Run `run_saved_forecast_backtest.py` and `03_uncertainty_analysis.py` using the project virtual environment; `01_fit_and_select.py` is an imported model module and deliberately refuses reselection. The 10-industry comparison reads local reference snapshots in `data/`. Exact results, source hashes, selection grids, and monthly date ranges are stored alongside these scripts.
