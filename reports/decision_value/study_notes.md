# Exploratory decision-layer value study

## Scope and preservation

This study compares the original four frozen forecasts, an equal arithmetic average of Ridge/forest/MLP, and a validation-selected shrinkage of that ML average toward the rolling mean. It uses the original 10 industries, every-fifth-decision holding grid, next-close execution, latest 500 completed **common rolling-mean residual vectors**, risk coefficient 0.5, 0/5/10/25 bp proportional costs, and CVaR levels 0.90 and 0.95. All forecasts and policies use the same dates within a matrix cell. CVaR 0.99 is omitted: only about two validation and six test holdings would enter its tail estimate.

The original configuration, test forecasts, original DRO report, and original control report were hash checked before and after the run and were unchanged. At 10 bp/0.95, replayed nominal, positive-radius DRO, cap, and turnover-control final wealth differs from the saved original results by at most about **$0.000008 per initial dollar**. The six policy labels are equal weights, nominal mean–CVaR, zero-radius DRO, a representative fixed positive radius **0.0032551**, 15% industry cap, and 0.01 L1 decision-time turnover budget. Zero-radius DRO is mathematically identical to nominal in this reformulation and is copied as a separate reported row. The positive radius is a previously documented sensitivity setting; validation's selected radius is **zero**.

All new 2015–2025 comparisons are **exploratory**, since this period was previously examined. The primary frozen-model and zero-radius conclusions remain the main analysis.

## Validation-selected shrinkage

The pure ML forecast is the equal average of Ridge, random forest, and MLP predictions. For a candidate ML weight `a`, the combined forecast is `(1-a) * rolling_mean + a * pure_ML`. Candidate weights were 0, 0.25, 0.5, 0.75, and 1. We chose by realized net mean-minus-0.5-CVaR utility on 150 nonoverlapping 2012–2014 validation holdings under the nominal rule, 10 bp cost, and CVaR 0.95. **Validation selected `a = 0`**, so the chosen shrinkage forecast equals the rolling mean under every decision rule. The pure ML average remains a separate diagnostic input. Component model settings had themselves been chosen using 2010–2014 validation, so this additional shrinkage selection reuses validation outcomes and is not an independent claim of optimality.

## Default decision comparison: 10 bp, CVaR 0.95

The full 288-row table, covering **6 forecast inputs × 6 decision rules × 4 costs × 2 CVaR levels**, is [`full_matrix_validation_test.csv`](full_matrix_validation_test.csv). Every row has validation and test wealth, annualized excess-return Sharpe, realized loss CVaR, maximum daily drawdown, mean L1 turnover, realized mean–CVaR utility, and paired forecast-versus-rolling intervals. The zero-radius and nominal rows agree; equal weights are identical across forecast inputs by construction. Below are selected test cells (utility is per five-day holding; larger is better):

| Forecast | Rule | Final wealth per $1 | Realized utility | Mean turnover |
| --- | --- | ---: | ---: | ---: |
| Rolling mean | Equal weight | 3.518 | -0.029228 | 0.0139 |
| Rolling mean | Nominal/zero radius | 1.945 | **-0.026208** | 0.0347 |
| Ridge | Nominal | 1.901 | -0.027322 | 0.1783 |
| Forest | Nominal | 1.136 | -0.037949 | 0.7977 |
| MLP | Nominal | 1.745 | -0.029892 | 0.1975 |
| Pure ML average | Nominal | 1.741 | -0.031426 | 0.3850 |
| Rolling mean | Positive fixed radius | 2.601 | -0.026604 | 0.0134 |
| Rolling mean | 15% cap | 2.825 | -0.026627 | 0.0211 |
| Rolling mean | Turnover budget | 2.087 | -0.026424 | 0.0129 |
| Ridge | Turnover budget | 2.210 | **-0.025808** | 0.0130 |
| Forest | Turnover budget | 2.508 | -0.025713 | 0.0134 |
| MLP | Turnover budget | 2.234 | **-0.025835** | 0.0129 |
| Pure ML average | Turnover budget | 2.295 | -0.025807 | 0.0131 |

At the default setting, Ridge minus rolling-mean utility **under the same turnover budget** is **+0.000616** per five-day holding, with a paired 12-holding moving-block 95% interval **[+0.000214, +0.000919]**. MLP's difference is **+0.000589**, interval **[+0.000196, +0.000874]**. These intervals are unadjusted across the matrix. A separate studentized max-statistic bootstrap over 16 nontrivial forecast comparisons at this one default setting gives simultaneous intervals **[+0.000102, +0.001129]** for Ridge and **[+0.000074, +0.001103]** for MLP; it does not correct for the full cost/CVaR search or earlier inspection of test outcomes. The pure ML average's simultaneous interval includes zero.

The pattern is **conditional**. At CVaR 0.90, Ridge and MLP with the turnover budget have near-zero or negative utility differences from rolling mean across all costs; at CVaR 0.95, the positive paired differences appear at 0/5/10 bp but lose clear support at 25 bp. Their nominal, cap, and representative positive-radius DRO results generally do not beat rolling mean under the same rule. Forest's dramatic improvement from nominal to a turnover budget is mainly the effect of constraining turnover: the rule reduces its mean turnover from about 0.798 to 0.013 and its utility gap versus rolling mean largely disappears. It does not establish standalone forest forecast value.

## Forecast, decision rule, and interaction

[`utility_attribution.csv`](utility_attribution.csv) decomposes every realized utility difference from rolling-mean nominal into (a) changing the forecast under nominal, (b) changing the rule with the rolling-mean forecast, and (c) the remaining forecast × rule interaction. This is an **arithmetic decomposition**, not causal attribution. At 10 bp/0.95, forest nominal forecast effect is **-0.011740**; the turnover-budget rule effect under rolling mean is **-0.000215**; their interaction is **+0.012451**, yielding a small positive forest-versus-rolling difference under that rule. Equal weights have zero forecast effect by definition. The selected shrinkage forecast has zero forecast effect because its ML weight is zero.

## Decision-relevant forecast errors

[`decision_relevant_errors.json`](decision_relevant_errors.json) compares paired absolute errors on the 552 common decision dates. The date groups are high/low quartiles of realized cross-industry return dispersion, baseline-policy net loss, and baseline-policy turnover, plus the previously saved prior-error state. The industry groups are five lower- and five higher-volatility industries, ranked using **2000–2009 training targets only**. The report includes paired calendar-block intervals for every model and group. Realized dispersion and loss are **ex-post descriptive groupings**, not usable predictors at the decision close; turnover is measured at execution.

The most decision-relevant negative finding is in the **high-loss quartile of the rolling-mean nominal policy**. Relative to rolling mean, Ridge's MAE improvement is **-0.000617** in decimal return (95% interval **[-0.001364, -0.000029]**), forest's is **-0.000945** (interval **[-0.001722, -0.000150]**), and the ML average's is **-0.000611** (interval **[-0.001261, -0.000048]**). Positive values would mean lower ML error. Some ML inputs perform better on low-loss dates, but that pattern does not support a general claim that they forecast important bad outcomes better. Industry and high-dispersion differences are small or uncertain; the forest is especially weak for higher-volatility industries.

## Prior-error uncertainty states

[`uncertainty_regime_results.json`](uncertainty_regime_results.json) reuses the existing completed-residual signal: **329 high** and **223 low** test decisions. It reports group-specific utility, realized CVaR, turnover, and a conditional-subsequence drawdown for every forecast × rule at 10 bp/0.95. The drawdown compounds only holdings in the selected group; it is **not a continuous investable wealth path**. Paired calendar-block intervals compare each forecast with rolling mean under the same rule and test the high-minus-low utility advantage.

For the turnover budget, Ridge's advantage over rolling mean is about **+0.000828 larger in high than low states**, but its interval **[-0.000041, +0.001520]** includes zero. MLP's analogous difference is **+0.001004**, interval **[+0.000155, +0.001645]**. These are exploratory subgroup results after previous test inspection, with many comparisons and a state rule that has already been examined; they do not justify choosing an ML model only in high states. Both high-state and low-state CVaR, drawdown, and turnover are in the linked JSON.

## Recommendation

Keep the original four forecasts, rolling-mean reference, and validation-selected zero-radius DRO as the **main project analysis**. Add this matrix as an **exploratory decision-layer robustness section**. It gives a more valuable result than a simple MAE ranking: ML forecasts generally hurt under unconstrained nominal optimization, but Ridge and MLP show a conditional utility gain when a tight turnover budget prevents their forecasts from causing large trades. The gain is sensitive to the CVaR level and is not validated as a universal policy. The validation-selected shrinkage combination rejects incremental ML input altogether. Do not select a new test-period winner or call the positive-radius and high-state findings confirmatory. A future confirmation would require later untouched data or a preregistered rolling evaluation that repeats all model, shrinkage, and policy selections inside past-only windows.

## Reproduction

From the project root, run `.venv/bin/python src/decision_value_study.py calibrate`, then `matrix`, then `.venv/bin/python src/analyze_decision_value.py`. Calibration writes the choice before the matrix stage can run. The saved matrix has 16 validation/test × cost × CVaR cells and 168,480 non-duplicate policy decision rows. Main results and original files are not overwritten. [`matrix_metrics.json`](matrix_metrics.json) contains all aggregated metrics; [`decision_rows.csv`](decision_rows.csv) contains the decision-level net returns, costs, and weights for audit.

An independent row audit found exactly 150 decisions per validation path and 552 per test path, no negative weights, a maximum weight-sum deviation of `3.4e-16`, and exact agreement between saved net returns and `(1 - cost × turnover) × (1 + gross return) - 1` at stored precision.
