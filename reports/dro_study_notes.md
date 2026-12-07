# Validation-calibrated Wasserstein DRO comparison

## Scope and preservation of the existing test setup

The existing frozen forecast settings, all four 2015–2025 forecast files, `config/decision_diagnostic.json`, and the earlier nominal decision report were left unchanged; their SHA-256 hashes were checked before and after this work. The DRO comparison uses the **same 552 test decisions**, next-close executions, five-trading-day holdings, ten industries, 500 completed joint residual vectors, CVaR confidence **0.95**, risk coefficient **0.5**, and proportional cost **0.001 per unit of L1 turnover**. The common rolling-mean residual bank preserves the controlled forecast comparison established in the nominal diagnostic.

The new files are `config/dro_validation_plan.json`, `config/dro_frozen_choice.json`, `src/dro_study.py`, `src/dro_uncertainty.py`, `reports/dro_validation_calibration.json`, `reports/dro_test_comparison.json`, `reports/dro_paired_bootstrap_intervals.json`, and `data/processed/dro_test_decisions.csv`. Calibration and test are separate commands: the calibration command reads only validation forecasts, writes the frozen radius, and the test command reads that frozen value without tuning it.

## Optimization model

For each model's forecast vector and the common latest 500 completed residual vectors, the scenario matrix is `forecast + residual`. The program minimizes empirical expected portfolio loss plus **0.5 times empirical CVaR of loss**, a Wasserstein robustness term, and transaction cost, subject to nonnegative weights summing to one. For the proposal's unrestricted-support type-1 Wasserstein ball with Euclidean ground norm, the exact convex reformulation adds

`epsilon * (1 + risk_aversion / (1 - confidence)) * L2_norm(weights)`

to the empirical mean–CVaR objective. Here the coefficient is `1 + 0.5 / 0.05 = 11`. This follows the max-of-affine loss reformulation in [Mohajerin Esfahani and Kuhn (2018)](https://doi.org/10.1007/s10107-017-1172-1). A zero radius recovers nominal mean–CVaR. The robust penalty encourages more diversified weights, but it does not ensure better realized wealth or calibrated coverage.

The adaptive rule uses the frozen base radius times the latest **20** completed residual norms' mean divided by the latest **252** completed norms' median, clipped to `[0.5, 2]`. It uses only residuals whose outcomes have exited by each decision close. This is the proposal's heuristic, not a confidence radius.

## Validation calibration: 2012–2014

At the end of 2011, only **498** validation residual vectors were fully observed. The first eligible calibration decision with at least 500 was **2012-01-04**. The 2010–2011 observations therefore provide residual warm-up; 150 nonoverlapping decisions from 2012–2014 calibrate one fixed radius using **rolling-mean forecasts only**. Using this model avoids reusing validation outcomes to select a nonlinear model and a radius together.

The radius scale is the median Euclidean norm of the latest 252 completed residual vectors on the first calibration decision: **0.0651021**. The predeclared fixed-radius multipliers are `0, 0.01, 0.02, 0.05, 0.10`, giving radii `0, 0.000651, 0.001302, 0.003255, 0.006510`. The selection criterion is the highest realized mean net five-day return minus **0.5 × realized 95% loss CVaR**, with ties toward smaller radius. The realized tail estimate averages the worst `ceil(0.05 × number of holdings)` losses, matching the existing diagnostic reporting convention.

| Radius multiplier | Validation final wealth | Validation realized mean–CVaR utility | Mean L1 turnover |
| ---: | ---: | ---: | ---: |
| 0 | 1.644 | **-0.011697** | 0.0384 |
| 0.01 | 1.655 | -0.011704 | 0.0236 |
| 0.02 | 1.693 | -0.011726 | 0.0191 |
| 0.05 | 1.704 | -0.011825 | 0.0134 |
| 0.10 | 1.703 | -0.012249 | 0.0082 |

The criterion selected **epsilon_0 = 0**. Positive radii raised validation wealth and reduced turnover, but worsened the chosen risk-adjusted utility because realized tail loss rose. The differences near zero are small and tail estimates from 150 holdings have only eight worst-tail observations. The frozen choice is therefore an honest *no-DRO* selection, not proof that positive robustness can never help.

## Test results under unchanged settings

Because the validation-selected base radius is zero, the primary fixed- and adaptive-radius policies coincide with nominal mean–CVaR. Re-solving at zero radius reproduced the earlier nominal weights to within **2.6 × 10^-5** per component at worst, and nominal final wealth to within **3 × 10^-7** per initial dollar. This validates the reformulation and confirms no hidden change to the test schedule or cost assumptions.

The positive radii from the **predeclared validation grid** were also evaluated as *exploratory sensitivity*, without choosing a new test winner. Selected examples below show fixed-radius results. All four models and both fixed and adaptive rules for every positive grid radius are in the JSON and decision CSV.

| Predictor and radius | Test final wealth | Realized mean–CVaR utility | Mean L1 turnover |
| --- | ---: | ---: | ---: |
| Rolling mean, nominal / frozen zero radius | 1.945 | -0.026208 | 0.0347 |
| Rolling mean, fixed 0.000651 | 2.104 | -0.025582 | 0.0270 |
| Rolling mean, fixed 0.006510 | 2.842 | -0.027567 | 0.0098 |
| Forest, nominal / frozen zero radius | 1.136 | -0.037949 | 0.7977 |
| Forest, fixed 0.006510 | 2.545 | -0.030139 | 0.2249 |
| Equal weight, same rebalance and cost rule | 3.518 | -0.029228 | 0.0139 |

Positive radii often reduced turnover and increased wealth under this single setting. For rolling mean, the smallest positive fixed radius improved observed utility slightly, whereas larger radii worsened it despite higher wealth. For forest, positive radii substantially improved utility relative to its nominal policy, but even the largest fixed radius did not match rolling-mean nominal utility or equal-weight wealth. Adaptive radius did not consistently beat fixed radius. Since **zero was selected on validation**, positive-radius test rows are sensitivity evidence, not a revised primary selection.

## Paired uncertainty and date checks

`src/dro_uncertainty.py` uses **2,000 paired moving-block bootstrap replications** of the 552 nonoverlapping five-day decisions, with blocks of 12 decisions (about a quarter). It reports percentile intervals for changes in mean net return and realized mean–CVaR utility, using common resampled date indices for paired policies. The intervals are descriptive and are not adjusted for the 48 policy comparisons. For rolling mean at radius **0.000651** versus nominal, the observed utility change is **+0.000627** per five-day holding and the 95% interval is **[-0.000414, +0.001643]**, which includes zero. Stronger forest radii have positive intervals against forest nominal in this exploratory grid, but that does not establish an overall superior policy.

The date audit checked that each residual vector's complete five-day outcome was available before inclusion; test residuals enter only after exit. All **45** saved policies have the same 552 decision dates and 24,840 total policy rows. Adjacent selected holdings meet at the same close: one exits when the next executes. Saved weights are nonnegative and sum to one, transaction costs match L1 turnover, and final wealth equals the product of saved net five-day returns. The last selected holding exits **2025-12-24**; the last four eligible test forecast dates are excluded to keep the grid nonoverlapping.

## Interpretation and remaining work

The study supports the project's core mechanism: forecast errors can be amplified into portfolio weights, while Wasserstein regularization can alter concentration and turnover. It **does not support a primary claim that DRO improves the chosen validation utility**, because validation selected zero radius. The positive-radius test patterns are useful sensitivity findings and should be presented as such. This is still a retrospective comparison on revised research returns with assumed execution and costs, not a tradable performance claim.

Before the final report, add the proposal's cost and CVaR-level sensitivity checks if time permits, and compare model-specific completed residual banks with the common bank used here. Show weight/concentration paths and drawdowns in the prototype, and distinguish forecast selection, validation radius choice, and exploratory test sensitivity. The already inspected 2015–2025 test results should not be described as a wholly blind new holdout.
