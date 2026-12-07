# Matched 17-industry cap comparison: 20% versus 30%

The only changed setting is the per-industry upper weight bound. Forecast files are byte-identical. Ridge alpha, LASSO alpha, PCA, K-means K, DRO radius, dates, assets, CVaR setting, and cost grid remain fixed. The radius was validated under 20%; this is a conditional sensitivity test, not an independently selected 30%-cap policy.

The table shows **30% minus 20%** at 10 bp. Intervals use 5,000 paired circular moving-block draws of 12 decisions. Positive wealth favors 30%; negative CVaR means lower tail loss with 30%. The intervals condition on the saved policy paths and do not repeat model selection.

| Policy | Wealth difference [95% interval] | CVaR difference, pp [95% interval] | Mean turnover difference [95% interval] |
|---|---:|---:|---:|
| equal | +0.000 [+0.000, +0.000] | +0.000 pp [+0.000 pp, +0.000 pp] | +0.000 [+0.000, +0.000] |
| nominal_trailing | -0.138 [-0.729, +0.354] | -0.036 pp [-0.174 pp, +0.101 pp] | +0.157 [+0.129, +0.183] |
| nominal_ridge | -0.190 [-0.910, +0.491] | -0.243 pp [-0.412 pp, -0.053 pp] | +0.006 [-0.005, +0.017] |
| dro_ridge | -0.167 [-0.795, +0.450] | -0.216 pp [-0.393 pp, -0.018 pp] | +0.007 [-0.001, +0.016] |
| nominal_gradient_boosting | -0.394 [-1.101, +0.021] | -0.213 pp [-0.413 pp, -0.034 pp] | +0.036 [+0.020, +0.054] |
| nominal_mlp | -0.444 [-1.325, +0.191] | -0.128 pp [-0.374 pp, +0.277 pp] | +0.013 [-0.000, +0.026] |
| nominal_lasso | -0.235 [-0.940, +0.518] | +0.025 pp [-0.213 pp, +0.309 pp] | +0.030 [+0.019, +0.042] |
| nominal_pca | -0.350 [-1.028, +0.237] | -0.091 pp [-0.307 pp, +0.166 pp] | +0.012 [-0.001, +0.024] |
| group_nominal | +0.440 [-0.131, +1.790] | -0.050 pp [-0.174 pp, +0.072 pp] | +0.013 [+0.002, +0.025] |
| group_dro | +0.379 [-0.056, +1.440] | -0.029 pp [-0.131 pp, +0.083 pp] | +0.015 [+0.006, +0.025] |

## Cost grid: terminal wealth

Each cap has its portfolio weights reoptimized at the listed assumed cost. These are point estimates; the paired intervals above are for 10 bp.

| Cost | Nominal Ridge 20% | Nominal Ridge 30% | DRO Ridge 20% | DRO Ridge 30% |
|---|---:|---:|---:|---:|
| 0 bp | 3.743 | 3.414 | 3.632 | 3.370 |
| 5 bp | 3.624 | 3.294 | 3.444 | 3.286 |
| 10 bp | 3.428 | 3.238 | 3.346 | 3.179 |
| 25 bp | 3.057 | 2.905 | 3.065 | 2.883 |

## Interpretation

For nominal Ridge, raising the cap changes wealth by -0.190 [-0.910, +0.491] and CVaR by -0.243 percentage points [-0.412 percentage points, -0.053 percentage points]. The wealth interval includes zero; the CVaR interval favors 30%. For DRO Ridge, the corresponding changes are -0.167 [-0.795, +0.450] in wealth and -0.216 percentage points [-0.393 percentage points, -0.018 percentage points] in CVaR. The group-nominal wealth change is +0.440 [-0.131, +1.790], which also includes zero. Equal weights are an implementation control: their weights and returns are identical across caps. The 40% K-means cluster cap required 0/590 relaxations at 20% and 0/590 at 30%. The cap choice followed inspection of the 20% results, so 30%-cap findings are exploratory.
