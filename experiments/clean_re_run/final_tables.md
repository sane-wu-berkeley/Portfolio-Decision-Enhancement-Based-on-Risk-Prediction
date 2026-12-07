# Final uncertainty tables

Paired circular moving-block bootstrap, 5,000 draws, fixed seed 20261204. A block contains 12 portfolio decisions; forecast blocks contain the corresponding 60 consecutive daily forecast dates. All ten industries move together within each date. Intervals are percentile 95% intervals. A negative loss difference favors the first model. Wealth starts at 1; differences use compounded five-day net returns. Forecast block starts are anchored every five daily dates. The resampling conditions on the already fitted policy return paths and does not repeat model selection. The 2026 segment has only about three 12-decision blocks, so its intervals are especially fragile.

## Forecast: combined_2015_2026

2947 daily forecast dates; 29470 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.368 [+0.045, +0.572] |
| ridge | -0.096 pp [-0.117 pp, -0.071 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.065 pp [-0.092 pp, -0.027 pp] | +0.025 [-0.138, +0.134] |
| mlp | -0.087 pp [-0.113 pp, -0.048 pp] | +0.595 [-0.006, +1.797] |
| lasso | -0.106 pp [-0.121 pp, -0.093 pp] | -0.128 [-0.412, +0.017] |
| pca2 | -0.099 pp [-0.115 pp, -0.082 pp] | -0.106 [-0.367, +0.028] |
| pca3 | -0.099 pp [-0.116 pp, -0.081 pp] | -0.107 [-0.362, +0.025] |

LASSO minus Ridge MAE: **-0.010 pp [-0.034 pp, +0.004 pp]**.

## Forecast: historical_2015_2025

2766 daily forecast dates; 27660 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.360 [+0.011, +0.571] |
| ridge | -0.094 pp [-0.115 pp, -0.067 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.061 pp [-0.089 pp, -0.021 pp] | +0.023 [-0.152, +0.140] |
| mlp | -0.084 pp [-0.111 pp, -0.043 pp] | +0.634 [-0.007, +1.912] |
| lasso | -0.104 pp [-0.118 pp, -0.090 pp] | -0.137 [-0.440, +0.017] |
| pca2 | -0.097 pp [-0.113 pp, -0.079 pp] | -0.119 [-0.394, +0.024] |
| pca3 | -0.097 pp [-0.114 pp, -0.078 pp] | -0.121 [-0.391, +0.020] |

LASSO minus Ridge MAE: **-0.010 pp [-0.036 pp, +0.004 pp]**.

## Forecast: short_2026

181 daily forecast dates; 1810 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.491 [+0.376, +0.631] |
| ridge | -0.137 pp [-0.174 pp, -0.103 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.127 pp [-0.152 pp, -0.103 pp] | +0.062 [+0.038, +0.084] |
| mlp | -0.136 pp [-0.171 pp, -0.105 pp] | +0.003 [-0.006, +0.009] |
| lasso | -0.141 pp [-0.177 pp, -0.112 pp] | +0.009 [+0.001, +0.018] |
| pca2 | -0.132 pp [-0.170 pp, -0.102 pp] | +0.087 [+0.053, +0.133] |
| pca3 | -0.131 pp [-0.168 pp, -0.101 pp] | +0.100 [+0.064, +0.144] |

LASSO minus Ridge MAE: **-0.005 pp [-0.013 pp, +0.003 pp]**.

## Decision policies at 10 bp: combined 2015-2026

Positive wealth difference favors the first policy; negative CVaR difference means lower tail loss.

| First policy minus second | Wealth difference [95% interval] | CVaR difference, percentage points [95% interval] |
|---|---:|---:|
| Equal weights - nominal Ridge | +0.076 [-0.845, +1.789] | +0.468 pp [+0.295 pp, +0.693 pp] |
| Nominal Ridge - DRO Ridge | +0.027 [-0.010, +0.099] | +0.001 pp [-0.010 pp, +0.008 pp] |
| Nominal Ridge - nominal trailing | +0.816 [+0.223, +2.140] | -0.099 pp [-0.340 pp, +0.093 pp] |
| Variable-cap group nominal - nominal Ridge (exploratory) | +0.238 [-0.817, +2.581] | +0.440 pp [+0.224 pp, +0.742 pp] |

## Cost sensitivity: nominal Ridge minus DRO Ridge

Each cost policy was reoptimized using the frozen settings. The recomputed wealth values matched the saved cost table.

| Cost | Wealth difference [95% interval] |
|---|---:|
| 0 bp | +0.000 [-0.037, +0.042] |
| 5 bp | -0.045 [-0.133, -0.005] |
| 10 bp | +0.027 [-0.010, +0.099] |
| 25 bp | +0.027 [-0.007, +0.077] |

## Variable group cap

The requested 40% cap was relaxed in **410/590** combined decisions; maximum effective cap **70%**. The group-policy interval above is exploratory and does not estimate the effect of a fixed 40% cap.
