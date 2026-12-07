# 10-industry cap sensitivity: 20%, 30%, and no cap

The 2015–September 2026 portfolio test uses the same saved 10-industry forecasts, assets, dates, return scenarios, model settings, CVaR confidence, and assumed costs. Only the **single-industry upper weight bound** changes. All policies stay long-only and fully invested. K-means cluster constraints are excluded from all three settings. The DRO radius was selected under the original 15% cap and is held fixed; this is an exploratory sensitivity, not a new validation-selected policy.

## Combined results at 10 bp

Wealth begins at 1. CVaR is the observed worst-5% five-day net loss; turnover is mean L1 weight change.

| Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |
|---|---:|---:|---:|---:|---:|---:|
| equal | 3.761 | 3.761 | 3.761 | 6.182% | 6.182% | 6.182% |
| nominal_trailing | 2.715 | 2.358 | 1.992 | 5.771% | 5.739% | 5.901% |
| nominal_ridge | 3.531 | 2.810 | 2.797 | 5.648% | 5.566% | 5.425% |
| dro_ridge | 3.493 | 2.845 | 2.723 | 5.637% | 5.559% | 5.430% |
| nominal_gradient_boosting | 3.224 | 2.750 | 2.353 | 5.464% | 5.370% | 5.605% |
| nominal_mlp | 3.370 | 2.889 | 2.718 | 5.600% | 5.569% | 5.405% |
| nominal_lasso | 3.561 | 3.240 | 2.796 | 5.553% | 5.514% | 5.624% |
| nominal_pca | 3.503 | 3.299 | 2.617 | 5.583% | 5.498% | 5.601% |

## Separate calendar slices at 10 bp

Each slice restarts wealth at 1; the 2026 check ends in September. Its 37 decisions make CVaR especially variable.

| Period | Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |
|---|---|---:|---:|---:|---:|---:|---:|
| historical_2015_2025 | equal | 3.518 | 3.518 | 3.518 | 6.365% | 6.365% | 6.365% |
| historical_2015_2025 | nominal_trailing | 2.578 | 2.243 | 1.931 | 5.956% | 5.951% | 6.067% |
| historical_2015_2025 | nominal_ridge | 3.369 | 2.696 | 2.674 | 5.850% | 5.767% | 5.619% |
| historical_2015_2025 | dro_ridge | 3.335 | 2.723 | 2.603 | 5.846% | 5.760% | 5.621% |
| short_2026 | equal | 1.063 | 1.063 | 1.063 | 1.828% | 1.828% | 1.828% |
| short_2026 | nominal_trailing | 1.053 | 1.078 | 1.034 | 2.142% | 2.339% | 2.806% |
| short_2026 | nominal_ridge | 1.046 | 1.035 | 1.036 | 2.344% | 2.344% | 2.346% |
| short_2026 | dro_ridge | 1.048 | 1.040 | 1.041 | 2.341% | 2.355% | 2.357% |

## Paired cap differences at 10 bp

5,000 paired circular moving-block draws of 12 decisions; 95% percentile intervals. Positive wealth favors the first setting. Negative CVaR means lower tail loss.

| Policy and comparison | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |
|---|---:|---:|---:|
| equal: cap30 - cap20 | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: cap30 - cap20 | -0.357 [-1.062, +0.089] | -0.032 pp [-0.272 pp, +0.282 pp] | +0.233 [+0.206, +0.260] |
| nominal_ridge: cap30 - cap20 | -0.721 [-1.893, -0.139] | -0.081 pp [-0.319 pp, +0.287 pp] | +0.038 [+0.024, +0.050] |
| dro_ridge: cap30 - cap20 | -0.648 [-1.779, -0.098] | -0.078 pp [-0.317 pp, +0.286 pp] | +0.033 [+0.021, +0.045] |
| nominal_gradient_boosting: cap30 - cap20 | -0.474 [-1.246, +0.020] | -0.094 pp [-0.307 pp, +0.237 pp] | +0.055 [+0.036, +0.076] |
| nominal_mlp: cap30 - cap20 | -0.482 [-1.444, +0.060] | -0.031 pp [-0.295 pp, +0.341 pp] | +0.027 [+0.012, +0.042] |
| nominal_lasso: cap30 - cap20 | -0.321 [-1.131, +0.280] | -0.039 pp [-0.287 pp, +0.292 pp] | +0.040 [+0.025, +0.054] |
| nominal_pca: cap30 - cap20 | -0.205 [-0.830, +0.458] | -0.085 pp [-0.293 pp, +0.184 pp] | +0.035 [+0.020, +0.048] |
| equal: no_cap - cap20 | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: no_cap - cap20 | -0.724 [-2.197, +0.615] | +0.130 pp [-0.228 pp, +0.603 pp] | +0.641 [+0.590, +0.692] |
| nominal_ridge: no_cap - cap20 | -0.734 [-2.364, +0.837] | -0.223 pp [-0.652 pp, +0.361 pp] | +0.076 [+0.057, +0.094] |
| dro_ridge: no_cap - cap20 | -0.770 [-2.326, +0.572] | -0.206 pp [-0.629 pp, +0.368 pp] | +0.068 [+0.050, +0.085] |
| nominal_gradient_boosting: no_cap - cap20 | -0.870 [-2.033, +0.028] | +0.141 pp [-0.517 pp, +1.202 pp] | +0.103 [+0.074, +0.134] |
| nominal_mlp: no_cap - cap20 | -0.652 [-2.000, +0.653] | -0.195 pp [-0.647 pp, +0.427 pp] | +0.069 [+0.045, +0.092] |
| nominal_lasso: no_cap - cap20 | -0.764 [-2.124, +0.508] | +0.071 pp [-0.532 pp, +0.934 pp] | +0.075 [+0.053, +0.098] |
| nominal_pca: no_cap - cap20 | -0.886 [-2.101, +0.142] | +0.018 pp [-0.597 pp, +0.952 pp] | +0.071 [+0.049, +0.092] |
| equal: no_cap - cap30 | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: no_cap - cap30 | -0.366 [-1.343, +0.813] | +0.163 pp [-0.061 pp, +0.442 pp] | +0.408 [+0.367, +0.450] |
| nominal_ridge: no_cap - cap30 | -0.013 [-0.788, +1.449] | -0.142 pp [-0.395 pp, +0.144 pp] | +0.038 [+0.023, +0.054] |
| dro_ridge: no_cap - cap30 | -0.122 [-0.845, +1.112] | -0.128 pp [-0.372 pp, +0.148 pp] | +0.035 [+0.021, +0.048] |
| nominal_gradient_boosting: no_cap - cap30 | -0.397 [-1.009, +0.241] | +0.235 pp [-0.232 pp, +0.977 pp] | +0.048 [+0.028, +0.067] |
| nominal_mlp: no_cap - cap30 | -0.170 [-0.887, +0.968] | -0.164 pp [-0.458 pp, +0.175 pp] | +0.041 [+0.026, +0.057] |
| nominal_lasso: no_cap - cap30 | -0.444 [-1.215, +0.459] | +0.110 pp [-0.280 pp, +0.656 pp] | +0.035 [+0.020, +0.051] |
| nominal_pca: no_cap - cap30 | -0.681 [-1.717, +0.031] | +0.104 pp [-0.374 pp, +0.813 pp] | +0.037 [+0.022, +0.053] |

## Cost sensitivity: terminal wealth

The optimizers are solved anew at each assumed proportional cost while all other settings stay fixed.

| Cost | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |
|---|---:|---:|---:|---:|---:|---:|
| 0 bp | 3.569 | 3.143 | 3.016 | 3.572 | 3.174 | 3.099 |
| 5 bp | 3.461 | 2.939 | 2.864 | 3.482 | 2.960 | 2.819 |
| 10 bp | 3.531 | 2.810 | 2.797 | 3.493 | 2.845 | 2.723 |
| 25 bp | 3.253 | 2.805 | 2.550 | 3.261 | 2.881 | 2.650 |

## Concentration at 10 bp

Active industries have target weight strictly above 1%. The maximum-weight frequency is measured over 590 matched rebalance dates. Full per-date metrics are in `concentration_metrics.csv`.

| Policy | Cap | Mean active | Mean largest weight | Mean effective assets | Max >50% |
|---|---:|---:|---:|---:|---:|
| nominal_trailing | cap20 | 6.10 | 20.00% | 5.45 | 0.00% |
| nominal_trailing | cap30 | 4.93 | 29.97% | 3.97 | 0.00% |
| nominal_trailing | no_cap | 3.35 | 61.41% | 2.28 | 66.10% |
| nominal_ridge | cap20 | 6.13 | 20.00% | 5.52 | 0.00% |
| nominal_ridge | cap30 | 5.24 | 29.79% | 4.23 | 0.00% |
| nominal_ridge | no_cap | 4.48 | 47.29% | 3.11 | 36.95% |
| dro_ridge | cap20 | 6.29 | 20.00% | 5.59 | 0.00% |
| dro_ridge | cap30 | 5.45 | 29.66% | 4.33 | 0.00% |
| dro_ridge | no_cap | 4.73 | 44.98% | 3.30 | 30.00% |
| equal | cap20 | 10.00 | 10.00% | 10.00 | 0.00% |
| equal | cap30 | 10.00 | 10.00% | 10.00 | 0.00% |
| equal | no_cap | 10.00 | 10.00% | 10.00 | 0.00% |

## Reproduction and limits

`run_cap_sensitivity.py` reads frozen clean-rerun forecast and return CSVs, checks the old 15%-cap result, and writes the three matched decision sets. `analyze_caps.py` reads those decision files for paired intervals and concentration. The 2026 data end September 2026. French industry portfolios are research constructs and transaction costs are assumed. The 20%, 30%, and no-cap settings were proposed after the original results were inspected; the intervals do not undo that inspection.
