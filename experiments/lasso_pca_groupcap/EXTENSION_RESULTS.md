# Team 5 extension feasibility test: LASSO, PCA, and K-means group cap

**Run date:** December 4, 2026. **Status:** Exploratory. The main risk-forecasting and portfolio analysis in `experiments/risk_forecast_final` was not changed. The 2015–2025 period was inspected in earlier project work, and the 2026 check covers only nine months of forecasts and 37 nonoverlapping portfolio decisions. Neither period was used to choose LASSO alpha, PCA dimension, K, or the group-cap rule.

## Prediction comparison

The target remains each industry's five-day realized root-mean-square daily return over earned days \(t+2,\ldots,t+6\). All features are available by decision close \(t\); execution is assumed at the next close. Monthly refits use trailing five-calendar-year windows and completed labels only. MAE below is in **percentage points of daily risk** (lower is better). QLIKE is unitless (lower is better).

| Model | Validation MAE / QLIKE | Exploratory 2015–25 MAE / QLIKE | 2026 MAE / QLIKE |
|---|---:|---:|---:|
| Original Ridge | **0.2890 / −8.2141** | 0.3728 / −7.8398 | 0.3689 / **−7.7282** |
| LASSO, training-CV alpha 0.01 | 0.2927 / −8.1999 | **0.3651 / −7.8887** | **0.3647** / −7.7216 |
| PCA 2 components + Ridge | 0.2928 / −8.1897 | 0.3692 / −7.8787 | 0.3734 / −7.6468 |
| PCA 3 components + Ridge | 0.2916 / −8.1814 | 0.3689 / −7.8812 | 0.3749 / −7.6350 |

**LASSO.** Four expanding, date-grouped time-series folds within 2000–2009 selected alpha 0.01 from six prespecified penalties using original-scale MAE. Each fold excluded training labels whose five-day exit reached its first validation date. On the full initial training decade, LASSO retained all three own-industry volatility horizons, both mean-return (momentum) features, the downside moment, VIX level, VIX change, and six industry indicators. It dropped all three cross-industry market-volatility features and four industry indicators. Across 201 monthly refits, log VIX was retained 100% of the time; VIX change 82%; five-day mean return 97%; and 20-day mean return 99%. Nonzero coefficients describe predictive selection under correlated features, **not** causal effects or proof that VIX is individually essential.

LASSO was slightly worse than Ridge on validation. Its later MAE was lower, but paired 20-trading-day block intervals for the MAE gain include zero in both 2015–2025 and 2026. The 2026 point gain is just 0.0042 percentage points, with interval [−0.0026, 0.0123]. Its 2026 QLIKE is slightly worse than Ridge's. This makes LASSO a useful **feature-selection and robustness check**, not a replacement for the validation-selected Ridge main model.

**PCA.** At each monthly refit, PCA standardized the ten industries' trailing-20-day log-risk vector using training dates only. The PC scores replaced the original Ridge's three market-volatility summary inputs; each industry's own risk, momentum, downside, VIX inputs, and industry identity were retained. The first three PCs explained, on average, 83.2%, 5.7%, and 3.3% of the monthly training-vector variance. Validation MAE selected three components over two. Despite that concentration of common variance, neither PCA model beat the original Ridge on validation or the short 2026 check. A same-window ten-repeat fit benchmark measured median preprocessing-plus-fit time of 1.45 ms for original Ridge and 4.03 ms for three-PC Ridge on this computer. PCA did **not** improve accuracy or fitting speed here.

## Decision comparison: K-means group cap

Ten industry feature vectors from **2000–2009 only** gave silhouette scores 0.431 for K=3 and 0.314 for K=4, selecting K=3. At each later rebalance, the clusters were recomputed from the preceding 252 daily returns through decision close, using industry mean return, RMS risk, downside RMS risk, and beta to the ten-industry mean. The same frozen Ridge risk forecast, 500 completed joint scenarios, 95% CVaR, 10-bp turnover cost, 15% individual cap, dates, and execution timing were used for both group-cap policies. The DRO radius stayed at the previously validation-selected 0.00025.

**Feasibility caveat:** With K=3, a strict 40% cap per group is often impossible together with the 15% individual cap. We therefore applied the *smallest common group cap* that restores feasibility, as specified before observing results. This relaxed 40% on 94/150 validation dates, 372/552 exploratory dates, and **37/37** 2026 dates. The maximum required cap was 42.5% on validation and 2026 dates and 70% on exploratory dates. Thus this run is an adaptive-feasibility group-cap policy, **not** a literal 40%-cap backtest on every date.

Terminal wealth starts at 1.00. CVaR is the observed worst-5% five-day **net loss** (lower is better). Turnover is average L1 weight change per rebalance.

| Period | Policy | Terminal wealth | Net-loss CVaR | Turnover |
|---|---|---:|---:|---:|
| Validation 2012–14 | Equal weights | 1.716 | 3.34% | 0.008 |
|  | 15% cap + nominal CVaR | **1.766** | **2.95%** | **0.062** |
|  | 15% cap + group cap + nominal CVaR | 1.716 | 3.20% | 0.174 |
|  | 15% cap + group cap + DRO | 1.710 | 3.19% | 0.165 |
| Exploratory 2015–25 | Equal weights | 3.518 | 6.37% | 0.014 |
|  | 15% cap + nominal CVaR | 3.514 | **5.90%** | **0.087** |
|  | 15% cap + group cap + nominal CVaR | 3.826 | 6.36% | 0.120 |
|  | 15% cap + group cap + DRO | **3.837** | 6.35% | 0.118 |
| Short 2026 check | Equal weights | **1.063** | **1.83%** | **0.019** |
|  | 15% cap + nominal CVaR | 1.048 | 2.16% | 0.060 |
|  | 15% cap + group cap + nominal CVaR | 1.024 | 2.16% | 0.089 |
|  | 15% cap + group cap + DRO | 1.027 | 2.17% | 0.084 |

The group cap increased wealth in the already-inspected 2015–2025 period, but its CVaR worsened from 5.90% to 6.36%, turnover rose, and it underperformed both the capped nominal policy and equal weights in 2026. The project's evaluation utility (mean five-day net return minus half the net-loss CVaR) also worsened relative to capped nominal Ridge in every period. On 2015–2025, the paired block interval for the group nominal policy's CVaR *reduction* versus capped nominal is [−0.79, −0.24] percentage points: it indicates a deterioration on that historical sample. Group DRO and group nominal are nearly identical; the positive radius does not rescue the group-cap rule. Because the later periods have been inspected and the 2026 CVaR tail contains only two decisions, these are descriptive feasibility findings rather than proof of future performance.

## Recommendation for the final report

1. **Include LASSO briefly as exploratory robustness.** It gives a concrete feature-selection result and weak later-period accuracy gains, while preserving Ridge as the main validation choice. Mention the paired uncertainty interval and the inability to infer causality from selected coefficients.
2. **Do not add PCA as a main method.** It compressed the common risk signal but did not improve validation or 2026 MAE or measured fit time. One sentence in a failed-methods or robustness paragraph is enough.
3. **Do not add the K-means group cap to the primary decision comparison.** The proposed 40% cap is frequently infeasible, the feasibility-adjusted version worsened the risk/turnover tradeoff, and 2026 wealth fell. It is a useful negative design experiment if space permits, with the relaxation rates prominently stated.

## Reproduction and checks

Run from the project root in the existing environment:

```text
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python experiments/lasso_pca_groupcap/run_forecast_extensions.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python experiments/lasso_pca_groupcap/run_group_cap.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python experiments/lasso_pca_groupcap/benchmark_fit_time.py
.venv/bin/python experiments/lasso_pca_groupcap/validate_outputs.py
```

Detailed settings are in `EXTENSION_DESIGN.md`. `forecast_extension_results.json` has the fold MAEs, nonzero coefficients, monthly selection frequencies, PC variance shares, all forecast metrics, and paired intervals. `group_cap_results.json` has silhouette scores, cap relaxations, portfolio metrics, and paired intervals. `fit_time_results.json` has ten measured repetitions. The per-date forecasts and per-rebalance cluster labels/weights are in CSV files. `output_checks.json` confirms exact matching to the original forecast targets and portfolio dates, and zero saved weight-cap violations.
