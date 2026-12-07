# Final uncertainty tables

Paired circular moving-block bootstrap, 5,000 draws, fixed seed 20261204. A block contains 12 portfolio decisions; forecast blocks contain the corresponding 60 consecutive daily forecast dates. All 17 industries move together within each date. Intervals are percentile 95% intervals. A negative loss difference favors the first model. Wealth starts at 1; differences use compounded five-day net returns. Forecast block starts are anchored every five daily dates. The resampling conditions on the already fitted policy return paths and does not repeat model selection. The 2026 segment has only about three 12-decision blocks, so its intervals are especially fragile.

## Forecast: combined_2015_2026

2947 daily forecast dates; 50099 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.533 [+0.462, +0.608] |
| ridge | -0.122 pp [-0.138 pp, -0.107 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.083 pp [-0.114 pp, -0.041 pp] | +0.133 [+0.044, +0.291] |
| mlp | -0.112 pp [-0.137 pp, -0.080 pp] | +0.078 [-0.010, +0.250] |
| lasso | -0.112 pp [-0.127 pp, -0.097 pp] | +0.035 [+0.011, +0.062] |
| pca2 | -0.122 pp [-0.137 pp, -0.108 pp] | +0.016 [-0.000, +0.031] |
| pca3 | -0.123 pp [-0.138 pp, -0.109 pp] | +0.004 [-0.015, +0.024] |

LASSO minus Ridge MAE: **+0.010 pp [+0.004 pp, +0.016 pp]**.

## Forecast: historical_2015_2025

2766 daily forecast dates; 47022 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.540 [+0.467, +0.614] |
| ridge | -0.120 pp [-0.136 pp, -0.105 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.079 pp [-0.111 pp, -0.035 pp] | +0.138 [+0.044, +0.311] |
| mlp | -0.109 pp [-0.134 pp, -0.075 pp] | +0.083 [-0.010, +0.266] |
| lasso | -0.110 pp [-0.125 pp, -0.095 pp] | +0.036 [+0.011, +0.065] |
| pca2 | -0.120 pp [-0.136 pp, -0.106 pp] | +0.012 [-0.003, +0.029] |
| pca3 | -0.122 pp [-0.137 pp, -0.107 pp] | +0.000 [-0.019, +0.020] |

LASSO minus Ridge MAE: **+0.010 pp [+0.004 pp, +0.016 pp]**.

## Forecast: short_2026

181 daily forecast dates; 3077 industry rows.

| Model | MAE minus trailing-5d, percentage points [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.434 [+0.332, +0.536] |
| ridge | -0.155 pp [-0.182 pp, -0.129 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.139 pp [-0.160 pp, -0.120 pp] | +0.048 [+0.030, +0.066] |
| mlp | -0.159 pp [-0.184 pp, -0.135 pp] | -0.007 [-0.016, +0.000] |
| lasso | -0.142 pp [-0.177 pp, -0.104 pp] | +0.024 [+0.005, +0.050] |
| pca2 | -0.141 pp [-0.170 pp, -0.108 pp] | +0.069 [+0.048, +0.090] |
| pca3 | -0.140 pp [-0.170 pp, -0.109 pp] | +0.068 [+0.047, +0.084] |

LASSO minus Ridge MAE: **+0.013 pp [-0.002 pp, +0.030 pp]**.

## Decision policies at 10 bp: combined 2015-2026

Positive wealth difference favors the first policy; negative CVaR difference means lower tail loss.

| First policy minus second | Wealth difference [95% interval] | CVaR difference, percentage points [95% interval] |
|---|---:|---:|
| Equal weights - nominal Ridge | +0.316 [-0.742, +3.773] | +0.984 pp [+0.740 pp, +1.218 pp] |
| Nominal Ridge - DRO Ridge | -0.014 [-0.096, +0.070] | +0.007 pp [-0.004 pp, +0.021 pp] |
| Nominal Ridge - nominal trailing | +1.139 [+0.301, +2.709] | -0.187 pp [-0.498 pp, +0.129 pp] |
| Variable-cap group nominal - nominal Ridge (exploratory) | -0.269 [-1.099, +1.211] | +0.474 pp [+0.136 pp, +0.931 pp] |

## Cost sensitivity: nominal Ridge minus DRO Ridge

Each cost policy was reoptimized using the frozen settings. The recomputed wealth values matched the saved cost table.

| Cost | Wealth difference [95% interval] |
|---|---:|
| 0 bp | -0.006 [-0.128, +0.104] |
| 5 bp | -0.000 [-0.114, +0.092] |
| 10 bp | -0.014 [-0.096, +0.070] |
| 25 bp | -0.020 [-0.138, +0.075] |

## Group-cap feasibility

The requested 40% cluster cap required relaxation, so this is a variable-cap policy. Relaxations: **45/590**; maximum effective cap **43%**. The 15% per-industry cap was fixed throughout. Group-policy results are exploratory.
