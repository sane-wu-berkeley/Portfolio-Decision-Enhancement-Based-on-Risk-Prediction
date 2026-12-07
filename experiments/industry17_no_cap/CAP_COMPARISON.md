# Matched 17-industry cap comparison

The same forecast file, model settings, dates, costs, and DRO radius are used for 20%, 30%, and no-cap policies. The no-cap portfolios remain long-only and fully invested. There is no cluster cap in the no-cap run; group-policy comparisons are omitted. The DRO radius was selected under the 20% cap and was not reselected.

## Combined 2015-2026 results at 10 bp

| Policy | 20% wealth | 30% wealth | No-cap wealth | 20% CVaR | 30% CVaR | No-cap CVaR |
|---|---:|---:|---:|---:|---:|---:|
| equal | 3.844 | 3.844 | 3.844 | 6.698% | 6.698% | 6.698% |
| nominal_trailing | 2.103 | 1.966 | 1.385 | 5.797% | 5.761% | 5.823% |
| nominal_ridge | 3.428 | 3.238 | 2.952 | 5.527% | 5.284% | 5.264% |
| dro_ridge | 3.346 | 3.179 | 3.081 | 5.549% | 5.333% | 5.302% |
| nominal_gradient_boosting | 2.914 | 2.520 | 2.249 | 5.687% | 5.474% | 5.505% |
| nominal_mlp | 3.499 | 3.055 | 3.185 | 5.646% | 5.518% | 5.364% |
| nominal_lasso | 3.350 | 3.115 | 3.281 | 5.530% | 5.556% | 5.705% |
| nominal_pca | 3.513 | 3.163 | 3.020 | 5.358% | 5.267% | 5.188% |

## Paired no-cap minus capped intervals

5,000 circular moving-block draws of 12 decisions, 95% percentile intervals. Positive wealth favors no cap; negative CVaR means lower tail loss with no cap.

| Policy and comparator | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Turnover difference [95% interval] |
|---|---:|---:|---:|
| equal: no cap - 20% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: no cap - 20% | -0.718 [-2.314, +0.105] | +0.026 pp [-0.317 pp, +0.383 pp] | +0.471 [+0.419, +0.523] |
| nominal_ridge: no cap - 20% | -0.476 [-1.649, +0.591] | -0.263 pp [-0.697 pp, +0.259 pp] | +0.016 [-0.001, +0.031] |
| dro_ridge: no cap - 20% | -0.265 [-1.248, +0.818] | -0.247 pp [-0.624 pp, +0.239 pp] | +0.019 [+0.006, +0.030] |
| nominal_gradient_boosting: no cap - 20% | -0.664 [-1.885, +0.097] | -0.183 pp [-0.637 pp, +0.404 pp] | +0.056 [+0.023, +0.088] |
| nominal_mlp: no cap - 20% | -0.314 [-1.735, +1.603] | -0.282 pp [-0.698 pp, +0.289 pp] | +0.027 [+0.009, +0.046] |
| nominal_lasso: no cap - 20% | -0.068 [-1.083, +2.079] | +0.175 pp [-0.245 pp, +0.682 pp] | +0.050 [+0.029, +0.070] |
| nominal_pca: no cap - 20% | -0.493 [-1.600, +0.597] | -0.170 pp [-0.543 pp, +0.272 pp] | +0.029 [+0.010, +0.047] |
| equal: no cap - 30% | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing: no cap - 30% | -0.581 [-1.864, +0.022] | +0.062 pp [-0.199 pp, +0.343 pp] | +0.314 [+0.271, +0.361] |
| nominal_ridge: no cap - 30% | -0.286 [-1.055, +0.399] | -0.020 pp [-0.339 pp, +0.354 pp] | +0.009 [-0.004, +0.021] |
| dro_ridge: no cap - 30% | -0.098 [-0.593, +0.508] | -0.031 pp [-0.290 pp, +0.294 pp] | +0.011 [+0.002, +0.020] |
| nominal_gradient_boosting: no cap - 30% | -0.271 [-1.085, +0.328] | +0.030 pp [-0.375 pp, +0.539 pp] | +0.019 [-0.003, +0.040] |
| nominal_mlp: no cap - 30% | +0.130 [-0.602, +1.609] | -0.154 pp [-0.392 pp, +0.076 pp] | +0.014 [-0.002, +0.030] |
| nominal_lasso: no cap - 30% | +0.167 [-0.428, +1.961] | +0.149 pp [-0.089 pp, +0.437 pp] | +0.020 [+0.002, +0.036] |
| nominal_pca: no cap - 30% | -0.143 [-0.783, +0.565] | -0.079 pp [-0.314 pp, +0.138 pp] | +0.017 [+0.002, +0.032] |

## Cost sensitivity: terminal wealth

| Cost | 20% nominal Ridge | 30% nominal Ridge | No-cap nominal Ridge | 20% DRO Ridge | 30% DRO Ridge | No-cap DRO Ridge |
|---|---:|---:|---:|---:|---:|---:|
| 0 bp | 3.743 | 3.414 | 3.180 | 3.632 | 3.370 | 3.422 |
| 5 bp | 3.624 | 3.294 | 3.014 | 3.444 | 3.286 | 3.217 |
| 10 bp | 3.428 | 3.238 | 2.952 | 3.346 | 3.179 | 3.081 |
| 25 bp | 3.057 | 2.905 | 2.825 | 3.065 | 2.883 | 2.910 |

## Uncapped concentration

| Policy | Maximum single-industry weight | Mean largest-industry weight | Decisions above 50% |
|---|---:|---:|---:|
| nominal_trailing | 100.0% | 60.6% | 397/590 |
| nominal_ridge | 74.2% | 45.9% | 207/590 |
| dro_ridge | 71.0% | 40.9% | 119/590 |

The no-cap experiment was requested after seeing capped results; comparisons are exploratory. Bootstrap intervals condition on the fitted policy paths and do not correct for this sequential inspection.
