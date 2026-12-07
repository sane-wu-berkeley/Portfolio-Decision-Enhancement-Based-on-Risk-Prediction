# Matched 17-industry cap comparison: 10%, 15%, 20%, 30%, and no cap

All five settings use the same saved forecasts, assets, dates, model choices, CVaR setting, assumed costs, and DRO radius. Only the per-industry upper bound changes for the eight common policies. The no-cap portfolios remain long-only and fully invested. The separate 40% K-means cluster constraint is reported only for capped runs. The radius was selected under 20% and was not reselected for 10%.

## Combined 2015–2026 outcomes at 10 bp

| Policy | 10% wealth | 15% wealth | 20% wealth | 30% wealth | No-cap wealth | 10% CVaR | 15% CVaR | 20% CVaR | 30% CVaR | No-cap CVaR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| equal | 3.844 | 3.844 | 3.844 | 3.844 | 3.844 | 6.698% | 6.698% | 6.698% | 6.698% | 6.698% |
| nominal_trailing | 2.648 | 2.388 | 2.103 | 1.966 | 1.385 | 6.064% | 5.900% | 5.797% | 5.761% | 5.823% |
| nominal_ridge | 3.444 | 3.528 | 3.428 | 3.238 | 2.952 | 5.998% | 5.714% | 5.527% | 5.284% | 5.264% |
| dro_ridge | 3.392 | 3.542 | 3.346 | 3.179 | 3.081 | 6.004% | 5.707% | 5.549% | 5.333% | 5.302% |
| nominal_gradient_boosting | 3.427 | 3.179 | 2.914 | 2.520 | 2.249 | 5.958% | 5.837% | 5.687% | 5.474% | 5.505% |
| nominal_mlp | 3.493 | 3.517 | 3.499 | 3.055 | 3.185 | 6.060% | 5.774% | 5.646% | 5.518% | 5.364% |
| nominal_lasso | 3.136 | 3.334 | 3.350 | 3.115 | 3.281 | 6.007% | 5.752% | 5.530% | 5.556% | 5.705% |
| nominal_pca | 3.542 | 3.532 | 3.513 | 3.163 | 3.020 | 5.951% | 5.592% | 5.358% | 5.267% | 5.188% |

## Paired 10%-minus-comparator intervals at 10 bp

5,000 circular moving-block draws of 12 decisions; 95% percentile intervals. Positive wealth favors 10%; negative CVaR means lower tail loss with 10%.

| Policy and comparator | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |
|---|---:|---:|---:|
| equal: 10% - 15% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 10% - 15% | +0.260 [-0.125, +1.206] | +0.164 pp [+0.011 pp, +0.310 pp] | -0.249 [-0.269, -0.228] |
| nominal_ridge: 10% - 15% | -0.084 [-0.690, +1.082] | +0.284 pp [+0.129 pp, +0.417 pp] | -0.024 [-0.036, -0.013] |
| dro_ridge: 10% - 15% | -0.150 [-0.774, +0.964] | +0.297 pp [+0.144 pp, +0.432 pp] | -0.023 [-0.034, -0.013] |
| nominal_gradient_boosting: 10% - 15% | +0.247 [-0.312, +1.594] | +0.122 pp [-0.181 pp, +0.338 pp] | -0.057 [-0.074, -0.041] |
| nominal_mlp: 10% - 15% | -0.024 [-0.580, +1.048] | +0.285 pp [+0.135 pp, +0.415 pp] | -0.037 [-0.050, -0.024] |
| nominal_lasso: 10% - 15% | -0.198 [-0.956, +0.511] | +0.255 pp [+0.103 pp, +0.382 pp] | -0.045 [-0.059, -0.031] |
| nominal_pca: 10% - 15% | +0.010 [-0.616, +1.336] | +0.359 pp [+0.209 pp, +0.495 pp] | -0.029 [-0.043, -0.015] |
| equal: 10% - 20% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 10% - 20% | +0.545 [-0.052, +2.040] | +0.267 pp [+0.032 pp, +0.485 pp] | -0.376 [-0.406, -0.347] |
| nominal_ridge: 10% - 20% | +0.016 [-0.953, +1.895] | +0.471 pp [+0.221 pp, +0.682 pp] | -0.047 [-0.063, -0.031] |
| dro_ridge: 10% - 20% | +0.046 [-0.889, +1.897] | +0.455 pp [+0.207 pp, +0.672 pp] | -0.040 [-0.055, -0.026] |
| nominal_gradient_boosting: 10% - 20% | +0.513 [-0.359, +2.562] | +0.271 pp [-0.299 pp, +0.663 pp] | -0.100 [-0.126, -0.075] |
| nominal_mlp: 10% - 20% | -0.006 [-0.886, +1.686] | +0.414 pp [+0.170 pp, +0.643 pp] | -0.061 [-0.077, -0.045] |
| nominal_lasso: 10% - 20% | -0.214 [-1.274, +0.922] | +0.477 pp [+0.254 pp, +0.664 pp] | -0.067 [-0.084, -0.050] |
| nominal_pca: 10% - 20% | +0.029 [-0.916, +1.956] | +0.593 pp [+0.318 pp, +0.831 pp] | -0.047 [-0.063, -0.031] |
| equal: 10% - 30% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 10% - 30% | +0.683 [-0.141, +2.560] | +0.303 pp [+0.051 pp, +0.535 pp] | -0.533 [-0.576, -0.491] |
| nominal_ridge: 10% - 30% | +0.206 [-1.047, +2.362] | +0.714 pp [+0.366 pp, +1.020 pp] | -0.053 [-0.068, -0.039] |
| dro_ridge: 10% - 30% | +0.213 [-1.003, +2.296] | +0.671 pp [+0.309 pp, +0.992 pp] | -0.048 [-0.061, -0.034] |
| nominal_gradient_boosting: 10% - 30% | +0.907 [-0.137, +3.448] | +0.484 pp [-0.161 pp, +0.971 pp] | -0.136 [-0.164, -0.110] |
| nominal_mlp: 10% - 30% | +0.439 [-0.720, +2.545] | +0.542 pp [-0.045 pp, +0.958 pp] | -0.074 [-0.093, -0.055] |
| nominal_lasso: 10% - 30% | +0.021 [-1.510, +1.628] | +0.451 pp [+0.089 pp, +0.720 pp] | -0.097 [-0.118, -0.076] |
| nominal_pca: 10% - 30% | +0.379 [-0.841, +2.592] | +0.684 pp [+0.351 pp, +0.998 pp] | -0.059 [-0.078, -0.040] |
| equal: 10% - none | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: 10% - none | +1.263 [+0.076, +4.106] | +0.241 pp [-0.152 pp, +0.602 pp] | -0.847 [-0.905, -0.789] |
| nominal_ridge: 10% - none | +0.492 [-1.103, +3.060] | +0.734 pp [+0.131 pp, +1.212 pp] | -0.063 [-0.080, -0.046] |
| dro_ridge: 10% - none | +0.311 [-1.199, +2.696] | +0.702 pp [+0.133 pp, +1.141 pp] | -0.059 [-0.074, -0.044] |
| nominal_gradient_boosting: 10% - none | +1.177 [-0.059, +4.124] | +0.454 pp [-0.648 pp, +1.162 pp] | -0.155 [-0.192, -0.120] |
| nominal_mlp: 10% - none | +0.308 [-1.703, +2.767] | +0.696 pp [-0.071 pp, +1.222 pp] | -0.088 [-0.110, -0.068] |
| nominal_lasso: 10% - none | -0.145 [-3.057, +1.667] | +0.302 pp [-0.258 pp, +0.745 pp] | -0.116 [-0.144, -0.090] |
| nominal_pca: 10% - none | +0.522 [-1.052, +3.057] | +0.763 pp [+0.348 pp, +1.142 pp] | -0.075 [-0.098, -0.054] |

## Cost sensitivity: terminal wealth

| Cost | 10% nominal Ridge | 15% nominal Ridge | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 10% DRO Ridge | 15% DRO Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 bp | 3.649 | 3.681 | 3.743 | 3.414 | 3.180 | 3.622 | 3.687 | 3.632 | 3.370 | 3.422 |
| 5 bp | 3.512 | 3.625 | 3.624 | 3.294 | 3.014 | 3.509 | 3.625 | 3.444 | 3.286 | 3.217 |
| 10 bp | 3.444 | 3.528 | 3.428 | 3.238 | 2.952 | 3.392 | 3.542 | 3.346 | 3.179 | 3.081 |
| 25 bp | 3.208 | 3.377 | 3.057 | 2.905 | 2.825 | 3.191 | 3.396 | 3.065 | 2.883 | 2.910 |

## Cluster-cap feasibility for the capped group policies

The requested 40% K-means cluster cap is separate from the single-industry cap. Any relaxation means the group policy is variable-cap, while the stated per-industry limit stays fixed.

| Industry cap | Relaxed decisions | Maximum effective cluster cap | Group nominal wealth | Group DRO wealth |
|---|---:|---:|---:|---:|
| 10% | 78/590 | 50.0% | 3.264 | 3.272 |
| 15% | 45/590 | 42.5% | 3.259 | 3.307 |
| 20% | 0/590 | 40.0% | 3.405 | 3.387 |
| 30% | 0/590 | 40.0% | 3.845 | 3.766 |

The 10% setting was requested after viewing the other cap results, so these comparisons are exploratory. The 2026 data end September 2026. French industry portfolios are research constructs and costs are assumed.
