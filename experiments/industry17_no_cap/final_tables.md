# No-cap uncertainty tables

Paired circular moving-block bootstrap: 5,000 percentile draws, 12 portfolio decisions per block, 60 daily forecast origins per forecast block. All 17 industries are resampled together by date. Wealth starts at 1. The intervals condition on saved return paths and do not repeat model selection.

## Forecast: combined_2015_2026

| Model | MAE minus trailing-5d, pp [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.533 [+0.462, +0.608] |
| ridge | -0.122 pp [-0.138 pp, -0.107 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.083 pp [-0.114 pp, -0.041 pp] | +0.133 [+0.044, +0.291] |
| mlp | -0.112 pp [-0.137 pp, -0.080 pp] | +0.078 [-0.010, +0.250] |
| lasso | -0.112 pp [-0.127 pp, -0.097 pp] | +0.035 [+0.011, +0.062] |
| pca2 | -0.122 pp [-0.137 pp, -0.108 pp] | +0.016 [-0.000, +0.031] |
| pca3 | -0.123 pp [-0.138 pp, -0.109 pp] | +0.004 [-0.015, +0.024] |

LASSO minus Ridge MAE: +0.010 pp [+0.004 pp, +0.016 pp]

## Forecast: historical_2015_2025

| Model | MAE minus trailing-5d, pp [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.540 [+0.467, +0.614] |
| ridge | -0.120 pp [-0.136 pp, -0.105 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.079 pp [-0.111 pp, -0.035 pp] | +0.138 [+0.044, +0.311] |
| mlp | -0.109 pp [-0.134 pp, -0.075 pp] | +0.083 [-0.010, +0.266] |
| lasso | -0.110 pp [-0.125 pp, -0.095 pp] | +0.036 [+0.011, +0.065] |
| pca2 | -0.120 pp [-0.136 pp, -0.106 pp] | +0.012 [-0.003, +0.029] |
| pca3 | -0.122 pp [-0.137 pp, -0.107 pp] | +0.000 [-0.019, +0.020] |

LASSO minus Ridge MAE: +0.010 pp [+0.004 pp, +0.016 pp]

## Forecast: short_2026

| Model | MAE minus trailing-5d, pp [95% interval] | QLIKE minus Ridge [95% interval] |
|---|---:|---:|
| trailing_5d | +0.000 pp [+0.000 pp, +0.000 pp] | +0.434 [+0.332, +0.536] |
| ridge | -0.155 pp [-0.182 pp, -0.129 pp] | +0.000 [+0.000, +0.000] |
| gradient_boosting | -0.139 pp [-0.160 pp, -0.120 pp] | +0.048 [+0.030, +0.066] |
| mlp | -0.159 pp [-0.184 pp, -0.135 pp] | -0.007 [-0.016, +0.000] |
| lasso | -0.142 pp [-0.177 pp, -0.104 pp] | +0.024 [+0.005, +0.050] |
| pca2 | -0.141 pp [-0.170 pp, -0.108 pp] | +0.069 [+0.048, +0.090] |
| pca3 | -0.140 pp [-0.170 pp, -0.109 pp] | +0.068 [+0.047, +0.084] |

LASSO minus Ridge MAE: +0.013 pp [-0.002 pp, +0.030 pp]

## Decision policies at 10 bp: combined 2015-2026

Positive wealth difference favors the first policy; negative CVaR difference means lower tail loss.

| First policy minus second | Wealth difference [95% interval] | CVaR difference, pp [95% interval] |
|---|---:|---:|
| Equal - nominal Ridge | +0.892 [-0.961, +5.593] | +1.434 pp [+0.849 pp, +1.937 pp] |
| Nominal Ridge - DRO Ridge | -0.129 [-0.447, +0.080] | -0.038 pp [-0.132 pp, +0.039 pp] |
| Nominal Ridge - nominal trailing | +1.567 [+0.329, +4.256] | -0.560 pp [-1.075 pp, +0.046 pp] |

## Cost sensitivity: nominal Ridge minus DRO Ridge

| Cost | Wealth difference [95% interval] |
|---|---:|
| 0 bp | -0.242 [-0.758, +0.009] |
| 5 bp | -0.204 [-0.626, +0.025] |
| 10 bp | -0.129 [-0.447, +0.080] |
| 25 bp | -0.085 [-0.338, +0.120] |

There are no single-industry or cluster upper-weight caps in any listed no-cap policy.
