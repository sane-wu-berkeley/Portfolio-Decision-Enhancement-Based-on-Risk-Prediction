# Frozen forecasts and nominal portfolio decision bridge

## Scope and artifacts

The four forecasting choices selected on 2010–2014 validation data were recorded in `config/frozen_models.json` **before** generating 2015–2025 test scores. `src/test_forecasts.py` produced four `*_test_predictions.csv` files in `data/processed/` and `reports/test_forecast_metrics.json`. It refits each model monthly on the preceding five calendar years of **completed** outcomes; completed earlier test outcomes may enter later test refits, but no test result changes the saved hyperparameters.

`src/decision_bridge.py` then ran a matched **nominal mean–CVaR diagnostic** on every fifth eligible test decision date. Its settings are fixed in `config/decision_diagnostic.json`; outputs are `data/processed/nominal_decision_bridge.csv` and `reports/nominal_decision_bridge_metrics.json`. This is a real-return historical comparison under stated execution and cost assumptions, **not** the proposal's final Wasserstein DRO study or a test of live tradability.

## Test forecast results

There are **2,760 eligible decision dates** and **27,600 industry forecasts per model**, with exactly matching date and industry keys. The last eligible decision is 2025-12-22 because its five-day outcome exits by 2025-12-31. All four methods had **132 monthly refits**. The selected neural network had no convergence warnings.

| Frozen model | Pooled five-day MAE | RMSE |
| --- | ---: | ---: |
| Rolling mean | **0.0208140** | **0.0309716** |
| Ridge, alpha 1 | 0.0208440 | 0.0310607 |
| Random forest, shallow | 0.0214700 | 0.0320791 |
| Neural network, alpha 100 | 0.0208584 | 0.0310752 |

Errors are decimals; multiply by 100 for percentage-point errors. The rolling mean has the smallest pooled test MAE and RMSE. No model's test forecast accuracy improves on it in this run. These industry/date errors are dependent because five-day labels overlap and industry returns move together. This table does not by itself tell us which portfolio policy is preferable.

## Controlled nominal decision comparison

For each decision date and model, the optimizer uses that model's forecast vector plus the **same latest 500 completed rolling-mean out-of-sample residual vectors**. The common residual bank isolates the effect of the forecast vector on the allocation; each ten-industry vector preserves historical cross-industry dependence. It includes validation residuals and, later, test residuals **only after their exit date**. The first test decision had 1,252 completed validation residual dates available, enough for the 500-vector window. At 2020-03-23, the newest eligible residual was from decision 2020-03-13; later decisions had not yet finished their holding periods.

The one fixed diagnostic setting minimizes empirical expected loss plus **0.5 × 95% CVaR** of loss plus **0.001 × L1 turnover** (10 basis points per absolute weight traded), subject to long-only weights summing to one. These parameters are illustrative and were not calibrated for the portfolio objective on validation data. A controlled calculation sets prior holdings to equal weights on each date to isolate forecast effects; a second, sequential calculation uses each strategy's actual drifted holdings and realized transaction costs. Both use [CVXPY's](https://www.cvxpy.org/) CLARABEL solver. Equal weights are rebalanced on the same dates and charged the same proportional cost rule.

The controlled, equal-start allocations differ from the rolling-mean allocation by the following average L1 weight distances (0 means identical, 2 is the maximum for long-only fully invested portfolios):

| Forecast model vs rolling mean | Mean forecast-vector L2 distance | Mean allocation L1 distance |
| --- | ---: | ---: |
| Ridge | 0.00886 | 0.494 |
| Random forest | 0.02213 | 1.119 |
| Neural network | 0.00910 | 0.539 |

This is direct evidence **within the specified optimizer and scenarios** that forecast changes can lead to substantial allocation changes. It does not isolate a causal effect in markets, and the magnitude depends on the chosen risk and cost parameters.

The sequential diagnostic has **552 nonoverlapping five-trading-day holdings**, with next-close executions from **2015-01-05** through the final exit on **2025-12-24**. The regular five-day grid excludes the last four candidate test decisions to avoid overlap. Starting wealth is one dollar at the first execution close. The table reports net wealth after the assumed costs and realized five-day loss CVaR; larger wealth and smaller CVaR are preferable, but they measure different objectives.

| Policy | Final wealth | Annualized growth | Realized 95% five-day loss CVaR | Mean L1 turnover |
| --- | ---: | ---: | ---: | ---: |
| Rebalanced equal weight | 3.518 | 12.17% | 0.0637 | 0.014 |
| Rolling-mean nominal optimizer | 1.945 | 6.26% | 0.0553 | 0.035 |
| Ridge nominal optimizer | 1.901 | 6.04% | 0.0575 | 0.178 |
| Forest nominal optimizer | 1.136 | 1.17% | 0.0773 | 0.798 |
| Neural-network nominal optimizer | 1.745 | 5.21% | 0.0624 | 0.198 |

Equal weight has the highest realized wealth under this setting, while the rolling-mean optimizer has lower realized five-day loss CVaR and the highest realized mean-minus-0.5-CVaR utility among these policies. The forest's large allocation changes and turnover coincide with poor realized results here. These descriptive outcomes should not be treated as stable rankings without sensitivity analysis and uncertainty intervals. The industry portfolios are research series, executable prices are absent, costs are assumed, and the 202609 French vintage revises past data.

## Date problems and checks

1. **Completed labels at test refits:** `test_forecasts.py` uses `exit_date <= refit_date`, so earlier test outcomes can enter a later monthly refit only after they are known. The first eligible test decision is **2015-01-02**. Test settings remain fixed from validation.
2. **Scenario residual timing:** An out-of-sample residual needs both a forecast and a realized five-day target. The decision diagnostic filters the residual bank by its exit date; using the latest prediction date alone would introduce future outcomes.
3. **Five trading returns after next-close execution:** Forecast targets and realized holding returns both run from `t+2` to `t+6`. Calendar-day arithmetic would misplace trades around weekends and holidays.
4. **Nonoverlapping holding schedule:** Selecting every fifth test decision makes each new execution close equal the previous holding's exit close. The next allocation is computed one trading close before execution using then-observable holdings; actual turnover is charged against the holdings after their final day's drift at the execution close.
5. **Year-end cutoff:** The prepared panel purges labels extending beyond 2025-12-31. The regular decision grid used for the diagnostic ends its last holding on **2025-12-24**, leaving the final few eligible forecast dates unused for this particular strategy comparison.

Checks confirmed matching forecast keys, 132 refits per model, score recomputation from saved forecasts, 552 five-day decisions with contiguous executions, valid nonnegative weights summing to one, net return arithmetic, and final wealth equal to the product of saved net holding returns. The residual bank's last eligible date was checked at early, middle, and late test decisions.

## What remains for the full proposal

The final policy study still needs validation-based choices of risk aversion, radius, and costs; nominal versus fixed- and adaptive-radius Wasserstein DRO comparisons; sensitivity analysis; uncertainty intervals; and the dashboard. The current diagnostic intentionally holds the residual bank common to all models to measure the forecast-to-allocation bridge. A later full policy comparison may use each model's own completed residual vectors, as stated in the proposal, and should report both variants clearly.
