# 13-asset mixed-universe forecasting and cap comparison

This exploratory experiment refits the existing model families on a new universe of equity industries plus approximate 1-year and 10-year Treasury returns and gold spot price returns. The training/validation/test dates and execution timing match the earlier work. All caps apply to **every asset**. Ridge, PCA, and the DRO radius were selected on this universe's validation period; LASSO and K-means settings were selected using training data. Fixed nonlinear-model settings come from the earlier pilot and are not historically pristine. Selected settings were held fixed across the five cap backtests. French industries are research portfolios; Treasury returns are approximations and gold has a source splice. No existing equity-only output was modified.

## Frozen selections

Ridge alpha 100.0; LASSO alpha 0.01; PCA components 2; K-means K 3; DRO radius 0.001. The radius was selected using the 20% cap on validation and then held fixed across all caps.

The selected radius is the largest value in the prespecified grid; this does not establish an optimum beyond that grid.

## Forecasts

MAE is in percentage points of next-five-day RMS daily return. QLIKE is unitless; lower is better. New-asset and industry MAEs are shown separately to reveal pooling effects.

| Model | Validation MAE all | Test MAE all | Test MAE industries | Test MAE new assets | Test QLIKE all |
|---|---:|---:|---:|---:|---:|
| trailing_5d | 0.331% | 0.404% | 0.471% | 0.180% | -7.559 |
| ridge | 0.256% | 0.318% | 0.371% | 0.144% | -8.556 |
| gradient_boosting | 0.282% | 0.337% | 0.395% | 0.145% | -8.517 |
| mlp | 0.259% | 0.325% | 0.379% | 0.143% | -3.674 |
| lasso | 0.260% | 0.311% | 0.362% | 0.142% | -8.612 |
| pca2 | 0.259% | 0.316% | 0.367% | 0.146% | -8.585 |
| pca3 | 0.259% | 0.316% | 0.367% | 0.145% | -8.582 |

Paired 95% moving-block intervals for combined-period MAE differences (percentage points; negative favors the first model):

| Forecast comparison | MAE difference [95% interval] |
|---|---:|
| Ridge minus trailing | -0.085 [-0.101, -0.066] |
| LASSO minus trailing | -0.092 [-0.103, -0.082] |
| PCA2 minus trailing | -0.088 [-0.101, -0.073] |
| LASSO minus Ridge | -0.007 [-0.024, +0.002] |

## Decision outcomes, combined 2015–September 2026 at 10 bp

Wealth starts at one. CVaR is observed worst-5% five-day net loss; turnover is mean L1 weight change.

| Cap | Policy | Wealth | CVaR | Sharpe | Max drawdown | Turnover | Mean-minus-half-CVaR |
|---|---|---:|---:|---:|---:|---:|---:|
| cap10 | equal | 3.247 | 4.752% | 0.663 | -29.07% | 0.015 | -2.158% |
| cap10 | nominal_trailing | 2.553 | 4.146% | 0.569 | -24.56% | 0.271 | -1.901% |
| cap10 | nominal_ridge | 2.853 | 4.110% | 0.658 | -24.69% | 0.069 | -1.864% |
| cap10 | dro_ridge | 2.890 | 4.106% | 0.667 | -24.63% | 0.064 | -1.860% |
| cap10 | nominal_gradient_boosting | 2.790 | 4.023% | 0.647 | -24.60% | 0.091 | -1.825% |
| cap10 | nominal_mlp | 2.845 | 4.140% | 0.649 | -25.96% | 0.072 | -1.879% |
| cap10 | nominal_lasso | 2.883 | 4.038% | 0.674 | -23.69% | 0.062 | -1.826% |
| cap10 | nominal_pca | 2.883 | 4.042% | 0.673 | -23.56% | 0.070 | -1.829% |
| cap15 | equal | 3.247 | 4.752% | 0.663 | -29.07% | 0.015 | -2.158% |
| cap15 | nominal_trailing | 2.090 | 3.486% | 0.481 | -22.21% | 0.489 | -1.608% |
| cap15 | nominal_ridge | 2.362 | 3.286% | 0.600 | -20.96% | 0.099 | -1.488% |
| cap15 | dro_ridge | 2.417 | 3.276% | 0.622 | -20.91% | 0.089 | -1.479% |
| cap15 | nominal_gradient_boosting | 2.254 | 3.252% | 0.569 | -20.24% | 0.129 | -1.479% |
| cap15 | nominal_mlp | 2.401 | 3.328% | 0.607 | -22.65% | 0.107 | -1.506% |
| cap15 | nominal_lasso | 2.377 | 3.176% | 0.633 | -18.59% | 0.093 | -1.433% |
| cap15 | nominal_pca | 2.362 | 3.219% | 0.621 | -19.55% | 0.105 | -1.455% |
| cap20 | equal | 3.247 | 4.752% | 0.663 | -29.07% | 0.015 | -2.158% |
| cap20 | nominal_trailing | 1.799 | 2.941% | 0.387 | -17.96% | 0.556 | -1.364% |
| cap20 | nominal_ridge | 2.011 | 2.755% | 0.519 | -17.37% | 0.107 | -1.253% |
| cap20 | dro_ridge | 2.091 | 2.719% | 0.566 | -17.44% | 0.091 | -1.228% |
| cap20 | nominal_gradient_boosting | 1.849 | 2.736% | 0.432 | -16.88% | 0.134 | -1.257% |
| cap20 | nominal_mlp | 2.073 | 2.800% | 0.531 | -19.50% | 0.117 | -1.269% |
| cap20 | nominal_lasso | 2.008 | 2.664% | 0.541 | -14.60% | 0.105 | -1.208% |
| cap20 | nominal_pca | 1.952 | 2.715% | 0.505 | -16.30% | 0.113 | -1.238% |
| cap30 | equal | 3.247 | 4.752% | 0.663 | -29.07% | 0.015 | -2.158% |
| cap30 | nominal_trailing | 1.408 | 2.160% | 0.164 | -9.70% | 0.533 | -1.018% |
| cap30 | nominal_ridge | 1.718 | 1.937% | 0.461 | -10.42% | 0.091 | -0.873% |
| cap30 | dro_ridge | 1.760 | 1.946% | 0.497 | -10.30% | 0.081 | -0.874% |
| cap30 | nominal_gradient_boosting | 1.572 | 1.971% | 0.337 | -12.45% | 0.113 | -0.905% |
| cap30 | nominal_mlp | 1.718 | 2.075% | 0.415 | -13.71% | 0.094 | -0.941% |
| cap30 | nominal_lasso | 1.703 | 1.940% | 0.465 | -10.77% | 0.089 | -0.876% |
| cap30 | nominal_pca | 1.664 | 1.925% | 0.431 | -10.48% | 0.094 | -0.873% |
| no_cap | equal | 3.247 | 4.752% | 0.663 | -29.07% | 0.015 | -2.158% |
| no_cap | nominal_trailing | 1.186 | 0.888% | -0.255 | -11.89% | 0.130 | -0.414% |
| no_cap | nominal_ridge | 1.192 | 0.743% | -0.277 | -9.36% | 0.023 | -0.341% |
| no_cap | dro_ridge | 1.231 | 1.111% | -0.090 | -9.80% | 0.068 | -0.519% |
| no_cap | nominal_gradient_boosting | 1.167 | 0.819% | -0.332 | -11.80% | 0.035 | -0.383% |
| no_cap | nominal_mlp | 1.195 | 0.743% | -0.262 | -9.44% | 0.029 | -0.341% |
| no_cap | nominal_lasso | 1.186 | 0.802% | -0.277 | -10.17% | 0.024 | -0.371% |
| no_cap | nominal_pca | 1.194 | 0.684% | -0.297 | -9.12% | 0.023 | -0.312% |

## Paired differences versus 20% cap

Positive wealth favors the first cap; negative CVaR means lower tail loss. 95% intervals are conditional on the inspected test paths.

| Cap and policy | Wealth difference [95%] | CVaR difference, pp [95%] |
|---|---:|---:|
| cap10, nominal_ridge | +0.842 [+0.111, +2.273] | +1.354 [+0.868, +1.794] |
| cap10, dro_ridge | +0.799 [+0.089, +2.198] | +1.387 [+0.937, +1.795] |
| cap15, nominal_ridge | +0.351 [+0.065, +0.863] | +0.531 [+0.266, +0.811] |
| cap15, dro_ridge | +0.326 [+0.051, +0.838] | +0.557 [+0.330, +0.796] |
| cap30, nominal_ridge | -0.293 [-0.790, +0.031] | -0.819 [-1.326, -0.489] |
| cap30, dro_ridge | -0.331 [-0.826, -0.019] | -0.773 [-1.275, -0.442] |
| no_cap, nominal_ridge | -0.820 [-1.826, -0.183] | -2.013 [-3.112, -1.263] |
| no_cap, dro_ridge | -0.860 [-1.760, -0.301] | -1.608 [-2.552, -0.988] |

## Paired policy differences within each cap

Each comparison uses the same assets, dates, and cost. Positive wealth favors the first policy.

| Cap | Equal minus nominal Ridge wealth [95%] | Nominal minus DRO Ridge wealth [95%] |
|---|---:|---:|
| cap10 | +0.393 [-0.230, +1.732] | -0.036 [-0.112, +0.023] |
| cap15 | +0.884 [-0.127, +3.038] | -0.055 [-0.158, +0.024] |
| cap20 | +1.235 [+0.025, +3.824] | -0.080 [-0.194, +0.022] |
| cap30 | +1.528 [+0.091, +4.476] | -0.042 [-0.135, +0.047] |
| no_cap | +2.055 [+0.477, +5.279] | -0.039 [-0.199, +0.111] |

## Requested 40% K-means group cap

Group policies are separate exploratory controls. If 40% conflicts with the single-asset cap and cluster sizes, the effective group limit is relaxed; no-cap excludes the group constraint.

| Single-asset cap | Relaxations | Maximum effective group cap | Group nominal wealth | Group DRO wealth |
|---|---:|---:|---:|---:|
| cap10 | 434/590 | 80.0% | 2.857 | 2.852 |
| cap15 | 299/590 | 70.0% | 2.598 | 2.644 |
| cap20 | 1/590 | 60.0% | 2.666 | 2.715 |
| cap30 | 0/590 | 40.0% | 2.701 | 2.688 |

## Average allocation by asset class at 10 bp

Weights are averages across the 590 combined-period rebalance dates; they do not account for weight drift during holding periods.

| Cap | Policy | Industries | Cash1Y | Bond10Y | Gold |
|---|---|---:|---:|---:|---:|
| cap10 | equal | 76.9% | 7.7% | 7.7% | 7.7% |
| cap10 | nominal_ridge | 70.0% | 10.0% | 10.0% | 10.0% |
| cap10 | dro_ridge | 70.0% | 10.0% | 10.0% | 10.0% |
| cap15 | equal | 76.9% | 7.7% | 7.7% | 7.7% |
| cap15 | nominal_ridge | 55.6% | 15.0% | 15.0% | 14.4% |
| cap15 | dro_ridge | 55.7% | 15.0% | 15.0% | 14.3% |
| cap20 | equal | 76.9% | 7.7% | 7.7% | 7.7% |
| cap20 | nominal_ridge | 43.8% | 20.0% | 20.0% | 16.2% |
| cap20 | dro_ridge | 44.5% | 20.0% | 19.9% | 15.5% |
| cap30 | equal | 76.9% | 7.7% | 7.7% | 7.7% |
| cap30 | nominal_ridge | 28.7% | 29.8% | 29.8% | 11.7% |
| cap30 | dro_ridge | 30.4% | 29.7% | 28.4% | 11.5% |
| no_cap | equal | 76.9% | 7.7% | 7.7% | 7.7% |
| no_cap | nominal_ridge | 3.2% | 93.1% | 3.2% | 0.5% |
| no_cap | dro_ridge | 11.8% | 68.1% | 17.3% | 2.9% |

In the no-cap nominal Ridge policy, average Cash1Y weight is 93.1%. Lower wealth under looser caps should therefore be read alongside the large shift toward the lower-risk Treasury approximation and its lower observed CVaR, rather than as a forecasting-score comparison.

## Cost sensitivity: terminal wealth

| Cost | cap10 nominal / DRO | cap15 nominal / DRO | cap20 nominal / DRO | cap30 nominal / DRO | no_cap nominal / DRO |
|---|---:|---:|---:|---:|---:|
| 0 bp | 2.971 / 2.997 | 2.595 / 2.574 | 2.165 / 2.215 | 1.801 / 1.831 | 1.208 / 1.281 |
| 5 bp | 2.911 / 2.930 | 2.467 / 2.493 | 2.084 / 2.146 | 1.757 / 1.783 | 1.198 / 1.241 |
| 10 bp | 2.853 / 2.890 | 2.362 / 2.417 | 2.011 / 2.091 | 1.718 / 1.760 | 1.192 / 1.231 |
| 25 bp | 2.795 / 2.818 | 2.253 / 2.288 | 1.929 / 1.970 | 1.612 / 1.690 | 1.177 / 1.201 |

The [CVaR confidence sensitivity](CVaR_SENSITIVITY.md) checks 0.90, 0.95, and exploratory 0.99 at the representative 20% cap.

`RESULTS.json` contains the 2015–25 and 2026 slices, all policy metrics, forecast QLIKE/MAE intervals, paired cap intervals, and exact selected settings. `concentration_metrics.csv` has per-date weights summary. The short 2026 check has only 37 separate decisions, so its tail estimates and block intervals are fragile. Cash1Y is a duration-based 1-year Treasury return approximation, not a risk-free cash account. A cap chosen after viewing later results is exploratory; bootstrap intervals do not reverse that selection. No optimization output should be read as live investable performance.
