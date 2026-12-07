# SNR enhancement test: 17 industries + 3 assets

**Exploratory results.** The 15% cap applies to all 20 assets. The underlying data, 2000–2009 training, 2010–2014 validation, 2015–September 2026 test, 10 bp base cost, 95% CVaR, 500 scenarios, monthly completed-label refits, and execution timing follow the frozen cross-asset protocol. Later periods were already inspected in the broader project. Treasury returns are yield approximations and gold has a source splice.

The baseline Ridge alpha (100.0) and PCA component count (2) were inherited from pre-2015 validation. LASSO alpha (0.03) was reproduced by four expanding training-only folds. The 15%-cap DRO radius **0.00025** was selected on baseline Ridge validation decisions and held fixed for all methods. The forecast combination is an untuned average of Ridge, LASSO, PCA-Ridge, and MLP. Validation selected **dro_pca_ridge** by mean return minus half CVaR before the new test evaluation.

## Forecast results

All models are evaluated against the **original unsmoothed** next-five-day RMS target. Lower MAE and QLIKE are better. Paired intervals compare daily-origin average losses against baseline Ridge.

| Forecast input | Validation MAE | Test MAE | Test QLIKE | Test MAE minus Ridge, pp [95%] | Test QLIKE minus Ridge [95%] |
|---|---:|---:|---:|---:|---:|
| trailing_5d | 0.387% | 0.473% | -7.285 | +0.108 [+0.092, +0.124] | +0.873 [+0.580, +1.247] |
| ridge | 0.299% | 0.364% | -8.158 | reference | reference |
| smooth_ridge | 0.306% | 0.367% | -8.180 | +0.003 [-0.007, +0.009] | -0.022 [-0.051, -0.001] |
| pca_ridge | 0.300% | 0.362% | -8.149 | -0.002 [-0.012, +0.005] | +0.009 [-0.010, +0.028] |
| sparse_ridge | 0.309% | 0.364% | -8.167 | -0.001 [-0.014, +0.007] | -0.009 [-0.040, +0.016] |
| combination | 0.299% | 0.363% | -8.169 | -0.002 [-0.006, +0.001] | -0.011 [-0.024, +0.001] |
| scaled_ridge | 0.304% | 0.369% | -8.141 | +0.004 [-0.004, +0.011] | +0.017 [-0.010, +0.044] |

## Portfolio outcomes at 10 bp

Wealth starts at one; CVaR is the observed worst-5% five-day net loss. Every saved target weight is nonnegative, sums to one, and respects the 15% cap.

| Policy | Wealth | CVaR | Mean L1 turnover | Excess Sharpe | Max drawdown |
|---|---:|---:|---:|---:|---:|
| equal | 3.506 | 5.699% | 0.016 | 0.612 | -33.62% |
| nominal_trailing_5d | 1.809 | 3.415% | 0.616 | 0.351 | -20.57% |
| nominal_ridge | 2.337 | 3.165% | 0.106 | 0.613 | -19.00% |
| nominal_smooth_ridge | 2.313 | 3.217% | 0.211 | 0.585 | -19.99% |
| nominal_pca_ridge | 2.341 | 3.136% | 0.109 | 0.616 | -18.73% |
| nominal_sparse_ridge | 2.411 | 3.213% | 0.123 | 0.630 | -20.04% |
| nominal_combination | 2.370 | 3.192% | 0.115 | 0.619 | -19.63% |
| nominal_scaled_ridge | 2.352 | 3.125% | 0.113 | 0.622 | -18.97% |
| dro_trailing_5d | 1.823 | 3.405% | 0.613 | 0.358 | -20.60% |
| dro_ridge | 2.384 | 3.167% | 0.101 | 0.632 | -19.00% |
| dro_smooth_ridge | 2.326 | 3.226% | 0.210 | 0.590 | -20.17% |
| dro_pca_ridge | 2.359 | 3.149% | 0.105 | 0.623 | -18.74% |
| dro_sparse_ridge | 2.391 | 3.229% | 0.121 | 0.622 | -20.00% |
| dro_combination | 2.363 | 3.208% | 0.111 | 0.616 | -19.70% |
| dro_scaled_ridge | 2.358 | 3.117% | 0.111 | 0.625 | -18.95% |

## Paired decision intervals at 10 bp

Positive wealth favors the first policy. These are unadjusted 95% intervals conditional on fitted policy paths.

| Comparison | Wealth difference [95%] | CVaR difference, pp [95%] |
|---|---:|---:|
| nominal smooth_ridge - nominal Ridge | -0.023 [-0.224, +0.211] | +0.052 [-0.018, +0.143] |
| nominal pca_ridge - nominal Ridge | +0.004 [-0.080, +0.109] | -0.029 [-0.086, +0.026] |
| nominal sparse_ridge - nominal Ridge | +0.075 [-0.121, +0.373] | +0.048 [-0.032, +0.152] |
| nominal combination - nominal Ridge | +0.033 [-0.058, +0.168] | +0.027 [-0.028, +0.113] |
| nominal scaled_ridge - nominal Ridge | +0.015 [-0.126, +0.173] | -0.040 [-0.169, +0.050] |
| nominal - DRO, trailing_5d | -0.014 [-0.050, +0.019] | +0.010 [-0.005, +0.035] |
| nominal - DRO, ridge | -0.048 [-0.103, -0.004] | -0.002 [-0.016, +0.009] |
| nominal - DRO, smooth_ridge | -0.012 [-0.070, +0.048] | -0.009 [-0.023, +0.005] |
| nominal - DRO, pca_ridge | -0.018 [-0.077, +0.043] | -0.014 [-0.028, +0.001] |
| nominal - DRO, sparse_ridge | +0.021 [-0.048, +0.091] | -0.016 [-0.041, +0.002] |
| nominal - DRO, combination | +0.006 [-0.043, +0.062] | -0.016 [-0.036, +0.001] |
| nominal - DRO, scaled_ridge | -0.006 [-0.061, +0.049] | +0.008 [-0.015, +0.026] |
| equal - validation-selected dro_pca_ridge | +1.147 [-0.316, +4.916] | +2.549 [+1.843, +3.277] |

## Interpretation

Against Ridge, the unadjusted paired MAE interval excludes zero in favor of none of the five SNR methods. The QLIKE interval favors smooth_ridge. The paired nominal-portfolio wealth interval excludes zero in favor of none of the five SNR methods. At 10 bp, the nominal-minus-DRO Ridge wealth interval is below zero, favoring DRO within this saved-path comparison, while its CVaR interval crosses zero. Equal weights have higher observed wealth than the validation-selected capped policy, but the wealth interval crosses zero and equal weights have higher CVaR. These tests are exploratory and multiple methods were compared; an interval excluding zero is not a confirmatory guarantee.

## Reproduction and limits

`validation_selection.json` records LASSO CV, monthly sparse support, and the 15%-cap radius search. `test_refit_audit.json` records every monthly training/exit cutoff. `BASELINE_REPRODUCTION.json` checks the unchanged main equal-weight and nominal Ridge paths. `RESULTS.json` includes validation, 2015–2025, 2026, 0/5/10/25 bp outcomes and all paired intervals. The combined test includes one late-2025 decision whose five-day outcome exits in 2026, so period decision counts do not add exactly. Training-label smoothing averages only v[t-4] through v[t] whose exits were complete at each refit; it does not smooth test outcomes. Cash1Y/Bond10Y are approximations, gold has a source change, and transaction costs are assumed. No live profitability or causal conclusion follows.
