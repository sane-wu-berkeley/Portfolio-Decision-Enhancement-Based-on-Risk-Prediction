# Team 5: risk forecasting and portfolio decisions

**Pre-prototype analysis completed December 3, 2026.** This package implements the revised project through data preparation, prediction, decision analysis, sensitivity checks, and interpretation. No dashboard or other prototype was built. The original return-prediction project and its outputs remain intact.

## Executive finding

The revised prediction task works: a monthly refitted, HAR-style Ridge model predicts subsequent five-day realized industry risk better than trailing five-day volatility, a simple average of 5/20/60-day volatilities, and a causal EWMA estimate. Its 2026 MAE is 0.369 percentage points of daily volatility versus 0.506, 0.409, and 0.404, respectively. A small neural network is nearly tied with Ridge in 2026; boosted trees are slightly worse. The earlier hope that nonlinear ML would dominate is **not** supported.

The decision finding is different. In 2015–2025, better Ridge risk inputs reduced turnover and improved the capped CVaR policy compared with trailing-risk inputs. In the short 2026 check, equal weights achieved higher net wealth and lower observed tail loss than the optimized portfolios. A positive Wasserstein radius selected on validation produced negligible additional benefit when nominal CVaR received the same 15% weight cap. Thus the project has a strong, reproducible forecast result and an honest negative or mixed DRO result; there is no evidence of live trading profitability.

## Data, timing, and scope

- [Kenneth French's official ten-industry daily portfolios](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html) and daily factor file supply the ten value-weighted research return series and risk-free rate. The archives in `data/raw` are frozen to the September 2026 CRSP vintage. Their original 2000–2025 extract has 6,539 dates; the separate extended extract adds 187 dates through September 30, 2026. The two historical extracts match exactly, row for row.
- [FRED's VIXCLS series](https://fred.stlouisfed.org/series/VIXCLS) supplies closing VIX. The frozen 2026 extract aligns to every industry date; historical VIX values match the earlier pilot extract. Source file hashes and counts are in `data/holdout_audit.json`.
- Information through close \(t\) produces a forecast; execution is assumed at close \(t+1\), and the five earned close-to-close returns are \(t+2,\dots,t+6\). The target is \(v_{i,t}=\sqrt{\frac15\sum_{h=2}^{6}r_{i,t+h}^{2}}\), the root-mean-square daily return during that holding period. It is a risk magnitude, not a directional return forecast.
- Monthly model refits use trailing five-calendar-year windows and only labels whose five-day exit has occurred before the refit. Scaling is fitted within each training window. The 2026 run had nine refits with 12,480–12,500 completed industry labels per refit.
- The long 2015–2025 period is exploratory because the earlier project already inspected it. The 2026 check was evaluated only after `FROZEN_DESIGN.md` recorded model settings, policy controls, radius grid, selection criterion, and metrics. It is a short historical holdout, not a prospective trading trial.

## Prediction results

MAE is in **percentage points of daily RMS volatility**; lower is better. The strong simple baselines were introduced after the initial pilot, so that comparison is a robustness check rather than an independently prespecified model contest.

| Risk forecast | Validation 2010–14 | Exploratory 2015–25 | Short 2026 check |
|---|---:|---:|---:|
| Trailing five-day RMS | 0.373 | 0.468 | 0.506 |
| Causal EWMA, decay 0.94 | 0.330 | 0.427 | 0.404 |
| Mean of 5/20/60-day RMS | 0.324 | 0.414 | 0.409 |
| HAR-style Ridge with VIX | **0.289** | **0.373** | **0.369** |
| Histogram gradient boosting | 0.325 | 0.405 | 0.381 |
| Small MLP | 0.293 | 0.383 | 0.369 |

Ridge was selected by validation MAE before the 2026 check. On 2026, its MAE reduction against the trailing five-day baseline is 0.137 percentage points, or 27.1%; a paired 20-trading-day block interval is [0.105, 0.171] percentage points. The corresponding reduction against EWMA is 0.035 percentage points, with interval [0.006, 0.069]. MLP and Ridge have essentially identical 2026 MAE; the paired interval for their difference includes zero. In the exploratory 2015–2025 period, Ridge's RMSE is nearly tied with the simple 5/20/60-day average, despite lower MAE. The 2020 shock year brought only a 0.7% MAE improvement over trailing five-day RMS, showing the model does not solve abrupt regime changes.

The top-decile high-volatility threshold was defined from 2000–2009 training labels: daily RMS 2.311%. In 2026, Ridge identified 31% of 106 high-volatility industry-period observations, versus 27% for trailing RMS. Its precision was 42% versus 27%. This is a secondary, imperfect event detector. A post-hoc VIX ablation increased 2026 Ridge MAE from 0.369 to 0.379 percentage points, but the paired interval for that VIX gain includes zero; do not claim the VIX variable itself is proven essential.

## Portfolio construction and fair comparison

Every risk model uses the **same** five-calendar-year rolling mean return forecast. At each rebalance, 500 fully completed joint industry residual vectors are standardized by their causal trailing volatility at origin, then scaled by the current model's risk prediction. This retains historical cross-industry dependence while imposing a location-scale approximation. The return forecast is common so differences can be attributed to the risk input or decision rule, subject to sampling uncertainty.

The primary optimizer minimizes 95% scenario CVaR plus 10 basis points per unit of L1 turnover. Both nominal CVaR and DRO are long-only, sum to one, and cap each industry at 15%. The unrestricted-support Euclidean-ground-norm type-1 Wasserstein formulation adds \(\varepsilon\|w\|_2/(1-\alpha)\) to the empirical CVaR objective; see [Mohajerin Esfahani and Kuhn (2018)](https://link.springer.com/article/10.1007/s10107-017-1172-1) for tractable Wasserstein DRO. Validation selected radius 0.00025 from {0, 0.0001, 0.00025, 0.0005, 0.001}, maximizing realized mean five-day net return minus 0.5 times empirical 95% net-loss CVaR. This criterion uses only 2012–2014 decisions, but that period was examined in earlier work, so the selection itself is exploratory.

All policies rebalance every five trading days using next-close execution; wealth deducts assumed costs and tracks the five earned daily closes. The cap and common dates make nominal versus DRO a matched comparison. Equal weight, inverse-Ridge-risk, uncapped nominal CVaR, capped nominal with all four forecast inputs, and capped Ridge DRO are controls. Terminal wealth starts at 1.00; CVaR is five-day **net loss** (lower is better); drawdown uses daily closes and execution-cost points; turnover is mean L1 turnover per rebalance.

| Policy, 10 bp cost, 95% CVaR | Validation wealth | 2015–25 wealth | 2015–25 CVaR | 2026 wealth | 2026 CVaR |
|---|---:|---:|---:|---:|---:|
| Equal weights | 1.716 | **3.518** | 6.37% | **1.063** | **1.83%** |
| Inverse Ridge risk | 1.725 | 3.183 | 6.09% | 1.060 | 1.97% |
| Capped nominal, trailing risk | 1.711 | 2.790 | 6.00% | 1.037 | 2.06% |
| Capped nominal, Ridge risk | **1.766** | 3.514 | 5.90% | 1.048 | 2.16% |
| Capped nominal, boosted risk | 1.726 | 3.258 | **5.78%** | 1.047 | 2.20% |
| Capped nominal, MLP risk | 1.729 | 3.479 | 5.90% | 1.048 | 2.16% |
| Capped Ridge DRO, radius 0.00025 | 1.762 | 3.499 | 5.90% | 1.049 | 2.16% |

The 2015–2025 capped Ridge policy has 0.087 mean turnover versus 0.414 with trailing-risk input; its paired mean five-day net-return gain is 0.041 percentage points, with block interval [0.010, 0.071]. Its 0.10 percentage-point CVaR advantage has interval [−0.07, 0.36], so the observed tail improvement is uncertain. On 2026, the Ridge policy's mean net return is 0.038 percentage points below equal weight per five-day block, with interval [−0.117, 0.050]. Its CVaR is 0.335 percentage points worse, and that estimate uses just **two** tail blocks. The selected DRO radius changes later-period mean returns by less than 0.001 percentage points per block versus the same capped nominal policy. It does not establish a material DRO benefit.

## Sensitivity and risk checks

Re-optimization at 0, 5, 10, and 25 basis points per unit traded and CVaR levels 0.90 and 0.95 is saved in `sensitivity_results.json`. Across these settings, capped Ridge DRO and capped nominal Ridge have near-identical five-day tail losses. For example, at 10 bp and 95% CVaR, their 2015–2025 wealth values are 3.499 and 3.514; at 25 bp they are 3.363 and 3.401. This is not a robust material gain from DRO. The 2026 comparisons remain short and similarly close.

A **post-hoc**, unselected scenario-history check uses 250 and 750 completed residual vectors instead of the primary 500. In 2015–2025, capped nominal Ridge wealth changes from 3.468 with 250 to 3.015 with 750, compared with 3.514 under 500; in 2026 it ranges from 1.052 to 1.060, versus 1.048 under 500. The radius provides no consistent advantage across those histories. This illustrates material sensitivity to the scenario window and must not be used to retrospectively pick a better setting.

The scenario model is a historical location-scale approximation, not a calibrated distributional coverage guarantee. The 500 residual vectors overlap in calendar time. CVaR in validation is based on eight realized blocks and in 2026 on two, so tail estimates are particularly unstable. Block intervals are paired and retain date-level industry dependence, but they do not correct selection bias, multiple comparisons, or the historical inspection of 2015–2025. The French industry portfolios are research constructs rather than executable ETFs; actual trading prices, spreads, and slippage are unavailable. Costs are assumptions, and the return forecast remains weak. These limits prevent claims of superior live returns.

## What should enter the final report

Use the revised risk-prediction question as the main project. Present Ridge's stable MAE improvement as the positive result and show the strong baseline and VIX checks. Treat the decision analysis as a **value-of-information test**: better risk predictions can improve turnover and historical policy outcomes, but a simple cap explains much of the apparent robustness, and positive-radius DRO does not reliably beat its matched nominal control. Keep the 2026 equal-weight outcome prominently visible. This is a substantive result aligned with the proposal's question, even though it is not a positive DRO result.

The next stage is only the prototype: a local interface for browsing the already frozen forecasts, weights, matched backtests, and sensitivity results. The interface should load these saved outputs, and should label the 2015–2025 period exploratory and the 2026 check short.

## Reproduction and output map

Run from the project root with the existing pinned environment:

```text
.venv/bin/python experiments/risk_forecast_final/prepare_holdout.py
.venv/bin/python experiments/risk_forecast_final/run_holdout_forecasts.py holdout
.venv/bin/python experiments/risk_forecast_final/run_decisions.py
.venv/bin/python experiments/risk_forecast_final/run_sensitivity.py
.venv/bin/python experiments/risk_forecast_final/run_lookback_check.py
.venv/bin/python experiments/risk_forecast_final/analyze_forecasts.py
.venv/bin/python experiments/risk_forecast_final/strong_baselines.py
.venv/bin/python experiments/risk_forecast_final/vix_ablation.py
.venv/bin/python experiments/risk_forecast_final/decision_uncertainty.py
```

`holdout_metrics.json`, `forecast_diagnostics.json`, `strong_baselines_results.json`, and `vix_ablation_results.json` contain prediction results. `validation_decision_results.json`, `test_decision_results.json`, `holdout_decision_results.json`, `decision_uncertainty.json`, `sensitivity_results.json`, and `lookback_results.json` contain the decision analysis. Per-date forecasts and portfolio weights are in the CSV files. `FROZEN_DESIGN.md` records decisions made before scoring 2026; `decision_weight_checks.json` confirms no saved long-only or 15%-cap violations. Exact original input hashes are in `data/raw/SOURCES.md` and `data/holdout_audit.json`.
