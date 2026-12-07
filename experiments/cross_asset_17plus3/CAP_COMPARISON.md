# 20-asset mixed-universe forecasting and cap comparison

This exploratory experiment refits the existing model families on a new universe of equity industries plus approximate 1-year and 10-year Treasury returns and gold spot price returns. The training/validation/test dates and execution timing match the earlier work. All caps apply to **every asset**. Ridge, PCA, and the DRO radius were selected on this universe's validation period; LASSO and K-means settings were selected using training data. Fixed nonlinear-model settings come from the earlier pilot and are not historically pristine. Selected settings were held fixed across the five cap backtests. French industries are research portfolios; Treasury returns are approximations and gold has a source splice. No existing equity-only output was modified.

## Frozen selections

Ridge alpha 100.0; LASSO alpha 0.03; PCA components 2; K-means K 4; DRO radius 0.0. The radius was selected using the 20% cap on validation and then held fixed across all caps.

The selected radius is zero, so nominal and DRO Ridge are the same policy under a given cap.

## Forecasts

MAE is in percentage points of next-five-day RMS daily return. QLIKE is unitless; lower is better. New-asset and industry MAEs are shown separately to reveal pooling effects.

| Model | Validation MAE all | Test MAE all | Test MAE industries | Test MAE new assets | Test QLIKE all |
|---|---:|---:|---:|---:|---:|
| trailing_5d | 0.387% | 0.473% | 0.524% | 0.180% | -7.285 |
| ridge | 0.299% | 0.364% | 0.403% | 0.144% | -8.158 |
| gradient_boosting | 0.334% | 0.391% | 0.434% | 0.148% | -8.061 |
| mlp | 0.301% | 0.373% | 0.414% | 0.144% | -8.026 |
| lasso | 0.310% | 0.370% | 0.410% | 0.142% | -8.137 |
| pca2 | 0.300% | 0.362% | 0.401% | 0.146% | -8.149 |
| pca3 | 0.301% | 0.362% | 0.400% | 0.145% | -8.148 |

Paired 95% moving-block intervals for combined-period MAE differences (percentage points; negative favors the first model):

| Forecast comparison | MAE difference [95% interval] |
|---|---:|
| Ridge minus trailing | -0.108 [-0.123, -0.092] |
| LASSO minus trailing | -0.103 [-0.115, -0.091] |
| PCA2 minus trailing | -0.110 [-0.124, -0.098] |
| LASSO minus Ridge | +0.006 [-0.006, +0.014] |

## Decision outcomes, combined 2015–September 2026 at 10 bp

Wealth starts at one. CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change.

| Cap | Policy | Wealth | CVaR | Sharpe | Max drawdown | Turnover | Mean-minus-half-CVaR |
|---|---|---:|---:|---:|---:|---:|---:|
| cap10 | equal | 3.506 | 5.699% | 0.612 | -33.62% | 0.016 | -2.610% |
| cap10 | nominal_trailing | 2.129 | 4.243% | 0.419 | -26.14% | 0.529 | -1.978% |
| cap10 | nominal_ridge | 2.813 | 4.107% | 0.642 | -24.53% | 0.101 | -1.864% |
| cap10 | dro_ridge | 2.813 | 4.107% | 0.642 | -24.53% | 0.101 | -1.864% |
| cap10 | nominal_gradient_boosting | 2.659 | 4.060% | 0.597 | -25.29% | 0.142 | -1.851% |
| cap10 | nominal_mlp | 2.937 | 4.103% | 0.658 | -25.46% | 0.119 | -1.854% |
| cap10 | nominal_lasso | 2.777 | 4.052% | 0.627 | -24.94% | 0.129 | -1.839% |
| cap10 | nominal_pca | 2.848 | 4.038% | 0.656 | -24.02% | 0.103 | -1.828% |
| cap15 | equal | 3.506 | 5.699% | 0.612 | -33.62% | 0.016 | -2.610% |
| cap15 | nominal_trailing | 1.809 | 3.415% | 0.351 | -20.57% | 0.616 | -1.597% |
| cap15 | nominal_ridge | 2.337 | 3.165% | 0.613 | -19.00% | 0.106 | -1.430% |
| cap15 | dro_ridge | 2.337 | 3.165% | 0.613 | -19.00% | 0.106 | -1.430% |
| cap15 | nominal_gradient_boosting | 2.275 | 3.295% | 0.562 | -21.89% | 0.147 | -1.499% |
| cap15 | nominal_mlp | 2.425 | 3.267% | 0.612 | -22.20% | 0.123 | -1.474% |
| cap15 | nominal_lasso | 2.395 | 3.252% | 0.618 | -20.25% | 0.139 | -1.469% |
| cap15 | nominal_pca | 2.341 | 3.136% | 0.616 | -18.73% | 0.109 | -1.415% |
| cap20 | equal | 3.506 | 5.699% | 0.612 | -33.62% | 0.016 | -2.610% |
| cap20 | nominal_trailing | 1.640 | 2.896% | 0.295 | -17.51% | 0.628 | -1.357% |
| cap20 | nominal_ridge | 2.067 | 2.618% | 0.581 | -16.16% | 0.098 | -1.180% |
| cap20 | dro_ridge | 2.067 | 2.618% | 0.581 | -16.16% | 0.098 | -1.180% |
| cap20 | nominal_gradient_boosting | 2.003 | 2.690% | 0.521 | -17.43% | 0.128 | -1.221% |
| cap20 | nominal_mlp | 2.099 | 2.678% | 0.571 | -18.20% | 0.119 | -1.207% |
| cap20 | nominal_lasso | 2.019 | 2.681% | 0.546 | -15.67% | 0.130 | -1.215% |
| cap20 | nominal_pca | 2.037 | 2.622% | 0.569 | -14.92% | 0.104 | -1.185% |
| cap30 | equal | 3.506 | 5.699% | 0.612 | -33.62% | 0.016 | -2.610% |
| cap30 | nominal_trailing | 1.371 | 2.183% | 0.128 | -11.66% | 0.566 | -1.034% |
| cap30 | nominal_ridge | 1.838 | 1.862% | 0.584 | -10.17% | 0.081 | -0.825% |
| cap30 | dro_ridge | 1.838 | 1.862% | 0.584 | -10.17% | 0.081 | -0.825% |
| cap30 | nominal_gradient_boosting | 1.743 | 1.954% | 0.488 | -11.84% | 0.108 | -0.879% |
| cap30 | nominal_mlp | 1.855 | 1.911% | 0.562 | -11.71% | 0.092 | -0.847% |
| cap30 | nominal_lasso | 1.798 | 1.971% | 0.540 | -11.84% | 0.110 | -0.883% |
| cap30 | nominal_pca | 1.835 | 1.866% | 0.587 | -10.68% | 0.082 | -0.827% |
| no_cap | equal | 3.506 | 5.699% | 0.612 | -33.62% | 0.016 | -2.610% |
| no_cap | nominal_trailing | 1.176 | 0.950% | -0.248 | -11.08% | 0.142 | -0.447% |
| no_cap | nominal_ridge | 1.200 | 0.743% | -0.254 | -9.63% | 0.022 | -0.340% |
| no_cap | dro_ridge | 1.200 | 0.743% | -0.254 | -9.63% | 0.022 | -0.340% |
| no_cap | nominal_gradient_boosting | 1.175 | 0.811% | -0.310 | -12.52% | 0.036 | -0.378% |
| no_cap | nominal_mlp | 1.193 | 0.791% | -0.262 | -10.25% | 0.028 | -0.365% |
| no_cap | nominal_lasso | 1.194 | 0.909% | -0.226 | -11.52% | 0.032 | -0.424% |
| no_cap | nominal_pca | 1.201 | 0.672% | -0.276 | -9.01% | 0.021 | -0.305% |

## Paired differences versus 20% cap

Positive wealth favors the first cap; negative CVaR means lower tail loss. 95% intervals are conditional on the inspected test paths.

| Cap and policy | Wealth difference [95%] | CVaR difference, pp [95%] |
|---|---:|---:|
| cap10, nominal_ridge | +0.746 [-0.040, +2.271] | +1.489 [+1.046, +1.980] |
| cap10, dro_ridge | +0.746 [-0.040, +2.271] | +1.489 [+1.046, +1.980] |
| cap15, nominal_ridge | +0.270 [-0.024, +0.800] | +0.547 [+0.368, +0.751] |
| cap15, dro_ridge | +0.270 [-0.024, +0.800] | +0.547 [+0.368, +0.751] |
| cap30, nominal_ridge | -0.229 [-0.685, +0.102] | -0.756 [-1.177, -0.442] |
| cap30, dro_ridge | -0.229 [-0.685, +0.102] | -0.756 [-1.177, -0.442] |
| no_cap, nominal_ridge | -0.867 [-1.815, -0.220] | -1.875 [-2.908, -1.130] |
| no_cap, dro_ridge | -0.867 [-1.815, -0.220] | -1.875 [-2.908, -1.130] |

## Paired policy differences within each cap

Each comparison uses the same assets, dates, and cost. Positive wealth favors the first policy.

| Cap | Equal minus nominal Ridge wealth [95%] | Nominal minus DRO Ridge wealth [95%] |
|---|---:|---:|
| cap10 | +0.693 [-0.319, +3.757] | +0.000 [+0.000, +0.000] |
| cap15 | +1.170 [-0.264, +5.116] | +0.000 [+0.000, +0.000] |
| cap20 | +1.439 [-0.221, +5.831] | +0.000 [+0.000, +0.000] |
| cap30 | +1.668 [-0.199, +6.433] | +0.000 [+0.000, +0.000] |
| no_cap | +2.306 [+0.264, +7.379] | +0.000 [+0.000, +0.000] |

## Requested 40% K-means group cap

Group policies are separate exploratory controls. If 40% conflicts with the single-asset cap and cluster sizes, the effective group limit is relaxed; no-cap excludes the group constraint.

| Single-asset cap | Relaxations | Maximum effective group cap | Group nominal wealth | Group DRO wealth |
|---|---:|---:|---:|---:|
| cap10 | 1/590 | 50.0% | 2.868 | 2.868 |
| cap15 | 0/590 | 40.0% | 2.762 | 2.762 |
| cap20 | 0/590 | 40.0% | 2.531 | 2.531 |
| cap30 | 0/590 | 40.0% | 2.360 | 2.360 |

## Average allocation by asset class at 10 bp

Weights are averages across the 590 combined-period rebalance dates; they do not account for weight drift during holding periods.

| Cap | Policy | Industries | Cash1Y | Bond10Y | Gold |
|---|---|---:|---:|---:|---:|
| cap10 | equal | 85.0% | 5.0% | 5.0% | 5.0% |
| cap10 | nominal_ridge | 70.0% | 10.0% | 10.0% | 10.0% |
| cap10 | dro_ridge | 70.0% | 10.0% | 10.0% | 10.0% |
| cap15 | equal | 85.0% | 5.0% | 5.0% | 5.0% |
| cap15 | nominal_ridge | 55.5% | 15.0% | 15.0% | 14.5% |
| cap15 | dro_ridge | 55.5% | 15.0% | 15.0% | 14.5% |
| cap20 | equal | 85.0% | 5.0% | 5.0% | 5.0% |
| cap20 | nominal_ridge | 43.4% | 20.0% | 20.0% | 16.7% |
| cap20 | dro_ridge | 43.4% | 20.0% | 20.0% | 16.7% |
| cap30 | equal | 85.0% | 5.0% | 5.0% | 5.0% |
| cap30 | nominal_ridge | 28.5% | 29.8% | 29.8% | 11.9% |
| cap30 | dro_ridge | 28.5% | 29.8% | 29.8% | 11.9% |
| no_cap | equal | 85.0% | 5.0% | 5.0% | 5.0% |
| no_cap | nominal_ridge | 3.1% | 93.1% | 3.3% | 0.5% |
| no_cap | dro_ridge | 3.1% | 93.1% | 3.3% | 0.5% |

In the no-cap nominal Ridge policy, average Cash1Y weight is 93.1%. Lower wealth under looser caps should therefore be read alongside the large shift toward the lower-risk Treasury approximation and its lower observed CVaR, rather than as a forecasting-score comparison.

## Cost sensitivity: terminal wealth

| Cost | cap10 nominal / DRO | cap15 nominal / DRO | cap20 nominal / DRO | cap30 nominal / DRO | no_cap nominal / DRO |
|---|---:|---:|---:|---:|---:|
| 0 bp | 2.976 / 2.976 | 2.524 / 2.524 | 2.197 / 2.197 | 1.970 / 1.970 | 1.213 / 1.213 |
| 5 bp | 2.867 / 2.867 | 2.427 / 2.427 | 2.106 / 2.106 | 1.894 / 1.894 | 1.202 / 1.202 |
| 10 bp | 2.813 / 2.813 | 2.337 / 2.337 | 2.067 / 2.067 | 1.838 / 1.838 | 1.200 / 1.200 |
| 25 bp | 2.817 / 2.817 | 2.258 / 2.258 | 1.987 / 1.987 | 1.796 / 1.796 | 1.188 / 1.188 |

The [CVaR confidence sensitivity](CVaR_SENSITIVITY.md) checks 0.90, 0.95, and exploratory 0.99 at the representative 20% cap.

`RESULTS.json` contains the 2015–25 and 2026 slices, all policy metrics, forecast QLIKE/MAE intervals, paired cap intervals, and exact selected settings. `concentration_metrics.csv` has per-date weights summary. The short 2026 check has only 37 separate decisions, so its tail estimates and block intervals are fragile. Cash1Y is a duration-based 1-year Treasury return approximation, not a risk-free cash account. A cap chosen after viewing later results is exploratory; bootstrap intervals do not reverse that selection. No optimization output should be read as live investable performance.
