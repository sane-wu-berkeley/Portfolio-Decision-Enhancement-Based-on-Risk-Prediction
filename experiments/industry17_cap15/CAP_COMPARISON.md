# Matched 17-industry cap comparison: 15%, 20%, 30%, and no cap

All four settings use the same saved forecasts, assets, dates, model choices, CVaR setting, assumed costs, and DRO radius. Only the per-industry upper bound changes for the eight common policies. The no-cap portfolios remain long-only and fully invested. The separate 40% K-means cluster constraint is reported only for capped runs. The radius was selected under 20% and was not reselected for 15%.

## Combined 2015–2026 outcomes at 10 bp

| Policy | 15% wealth | 20% wealth | 30% wealth | No-cap wealth | 15% CVaR | 20% CVaR | 30% CVaR | No-cap CVaR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| equal | 3.844 | 3.844 | 3.844 | 3.844 | 6.698% | 6.698% | 6.698% | 6.698% |
| nominal_trailing | 2.388 | 2.103 | 1.966 | 1.385 | 5.900% | 5.797% | 5.761% | 5.823% |
| nominal_ridge | 3.528 | 3.428 | 3.238 | 2.952 | 5.714% | 5.527% | 5.284% | 5.264% |
| dro_ridge | 3.542 | 3.346 | 3.179 | 3.081 | 5.707% | 5.549% | 5.333% | 5.302% |
| nominal_gradient_boosting | 3.179 | 2.914 | 2.520 | 2.249 | 5.837% | 5.687% | 5.474% | 5.505% |
| nominal_mlp | 3.517 | 3.499 | 3.055 | 3.185 | 5.774% | 5.646% | 5.518% | 5.364% |
| nominal_lasso | 3.334 | 3.350 | 3.115 | 3.281 | 5.752% | 5.530% | 5.556% | 5.705% |
| nominal_pca | 3.532 | 3.513 | 3.163 | 3.020 | 5.592% | 5.358% | 5.267% | 5.188% |

## Paired 15%-minus-comparator intervals at 10 bp

5,000 circular moving-block draws of 12 decisions; 95% percentile intervals. Positive wealth favors 15%; negative CVaR means lower tail loss with 15%.

| Policy and comparator | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |
|---|---:|---:|---:|
| equal: 15% - 20% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 15% - 20% | +0.285 [-0.039, +1.008] | +0.103 pp [-0.032 pp, +0.229 pp] | -0.128 [-0.145, -0.111] |
| nominal_ridge: 15% - 20% | +0.100 [-0.394, +0.935] | +0.187 pp [+0.061 pp, +0.301 pp] | -0.022 [-0.032, -0.013] |
| dro_ridge: 15% - 20% | +0.195 [-0.247, +1.048] | +0.158 pp [+0.036 pp, +0.265 pp] | -0.017 [-0.026, -0.008] |
| nominal_gradient_boosting: 15% - 20% | +0.266 [-0.166, +1.159] | +0.149 pp [-0.123 pp, +0.366 pp] | -0.043 [-0.061, -0.025] |
| nominal_mlp: 15% - 20% | +0.019 [-0.512, +0.813] | +0.128 pp [+0.002 pp, +0.259 pp] | -0.024 [-0.036, -0.013] |
| nominal_lasso: 15% - 20% | -0.015 [-0.523, +0.608] | +0.222 pp [+0.063 pp, +0.341 pp] | -0.022 [-0.034, -0.010] |
| nominal_pca: 15% - 20% | +0.019 [-0.458, +0.811] | +0.234 pp [+0.074 pp, +0.384 pp] | -0.018 [-0.028, -0.007] |
| equal: 15% - 30% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 15% - 30% | +0.423 [-0.225, +1.598] | +0.139 pp [-0.033 pp, +0.306 pp] | -0.284 [-0.318, -0.249] |
| nominal_ridge: 15% - 30% | +0.290 [-0.602, +1.579] | +0.430 pp [+0.184 pp, +0.652 pp] | -0.029 [-0.040, -0.017] |
| dro_ridge: 15% - 30% | +0.362 [-0.434, +1.628] | +0.374 pp [+0.121 pp, +0.603 pp] | -0.024 [-0.034, -0.014] |
| nominal_gradient_boosting: 15% - 30% | +0.659 [-0.005, +2.129] | +0.362 pp [-0.026 pp, +0.716 pp] | -0.079 [-0.102, -0.056] |
| nominal_mlp: 15% - 30% | +0.463 [-0.424, +1.863] | +0.256 pp [-0.218 pp, +0.584 pp] | -0.037 [-0.054, -0.019] |
| nominal_lasso: 15% - 30% | +0.220 [-0.905, +1.415] | +0.196 pp [-0.166 pp, +0.454 pp] | -0.052 [-0.069, -0.036] |
| nominal_pca: 15% - 30% | +0.369 [-0.447, +1.531] | +0.325 pp [+0.075 pp, +0.563 pp] | -0.030 [-0.045, -0.013] |
| equal: 15% - none | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 15% - none | +1.004 [+0.051, +3.118] | +0.077 pp [-0.275 pp, +0.398 pp] | -0.599 [-0.654, -0.545] |
| nominal_ridge: 15% - none | +0.576 [-0.717, +2.313] | +0.450 pp [-0.094 pp, +0.857 pp] | -0.038 [-0.054, -0.023] |
| dro_ridge: 15% - none | +0.461 [-0.743, +2.034] | +0.405 pp [-0.098 pp, +0.771 pp] | -0.036 [-0.048, -0.024] |
| nominal_gradient_boosting: 15% - none | +0.930 [+0.006, +2.809] | +0.332 pp [-0.498 pp, +0.887 pp] | -0.099 [-0.134, -0.064] |
| nominal_mlp: 15% - none | +0.333 [-1.585, +2.205] | +0.410 pp [-0.246 pp, +0.865 pp] | -0.052 [-0.071, -0.032] |
| nominal_lasso: 15% - none | +0.053 [-2.453, +1.401] | +0.047 pp [-0.518 pp, +0.477 pp] | -0.072 [-0.093, -0.051] |
| nominal_pca: 15% - none | +0.512 [-0.706, +2.086] | +0.404 pp [+0.011 pp, +0.740 pp] | -0.046 [-0.067, -0.027] |

## Cost sensitivity: terminal wealth

| Cost | 15% nominal Ridge | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 15% DRO Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 bp | 3.681 | 3.743 | 3.414 | 3.180 | 3.687 | 3.632 | 3.370 | 3.422 |
| 5 bp | 3.625 | 3.624 | 3.294 | 3.014 | 3.625 | 3.444 | 3.286 | 3.217 |
| 10 bp | 3.528 | 3.428 | 3.238 | 2.952 | 3.542 | 3.346 | 3.179 | 3.081 |
| 25 bp | 3.377 | 3.057 | 2.905 | 2.825 | 3.396 | 3.065 | 2.883 | 2.910 |

## Cluster-cap feasibility for the capped group policies

The requested 40% K-means cluster cap is separate from the single-industry cap. Any relaxation means the group policy is variable-cap, while the stated per-industry limit stays fixed.

| Industry cap | Relaxed decisions | Maximum effective cluster cap | Group nominal wealth | Group DRO wealth |
|---|---:|---:|---:|---:|
| 15% | 45/590 | 42.5% | 3.259 | 3.307 |
| 20% | 0/590 | 40.0% | 3.405 | 3.387 |
| 30% | 0/590 | 40.0% | 3.845 | 3.766 |

The 15% setting was requested after viewing the other cap results, so these comparisons are exploratory. The 2026 data end September 2026. French industry portfolios are research constructs and costs are assumed.
