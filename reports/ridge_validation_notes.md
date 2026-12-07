# Ridge regression: validation run

## What was built

`src/ridge_validation.py` fits a separate ridge regression for each of the ten industries and refits at the same **60 monthly dates** as the rolling-mean baseline. It reads `data/processed/modeling_panel.csv` and writes:

- `data/processed/ridge_validation_predictions.csv`: selected model's 12,520 validation forecasts, with decision, execution, exit, refit, and training-window dates, plus the actual return and training count.
- `reports/ridge_validation_metrics.json`: the candidate penalty grid, pooled validation scores for every penalty, selected penalty, per-industry scores, and matched rolling-mean comparison.

The eight inputs are 5/20/60-day momentum and volatility plus the cross-industry mean and dispersion of five-day momentum. They are known at each decision close. The target is the prepared five-trading-day return earned **after** next-close execution. No target standardization was used; returns remain in decimal units.

## Fitting and selection

For each industry at each monthly refit, use the prior **five calendar years** of panel decision dates, retaining only rows with `exit_date <= refit_date` and excluding the refit date itself. Completed outcomes from earlier validation months may enter later refits. The earliest refit, **2010-01-04**, has 1,252 labels per industry; the last, **2014-12-01**, has 1,247. The count across refits ranges from 1,246 to 1,252.

Center and scale each of the eight features using **that refit's eligible training rows only**. A zero-variance feature receives scale 1 after centering. Fit an unpenalized intercept and ridge coefficients by minimizing the mean squared error plus `alpha * sum(coefficients squared)`. Predictions through the remainder of the month use the fitted model and its frozen training-window scaling.

The common penalty grid is `0.0001, 0.001, 0.01, 0.1, 1, 3, 10, 30`. The first, narrower grid ended at `1` and chose that boundary; the larger grid was run before fixing the choice. Select **one common alpha for all industries and refits** by lowest pooled validation MAE, with RMSE and then smaller alpha as tie-breakers. The selected value is **alpha = 1**. Alpha `3` had a slightly lower RMSE, but MAE was the declared selection metric. The full grid scores are in the metrics JSON. Selection on validation data makes its reported advantage optimistic; the later test period is needed for an unbiased comparison.

## Result and interpretation

| Model | Validation forecasts | MAE | RMSE |
| --- | ---: | ---: | ---: |
| Rolling mean | 12,520 | 0.0181404 | 0.0247085 |
| Ridge, selected alpha 1 | 12,520 | 0.0180960 | 0.0246834 |

Ridge's pooled MAE is lower by **0.0000444** in return units, or about **0.00444 percentage points**. Its RMSE is lower by **0.0000251** in return units. These are small descriptive differences on overlapping, cross-industry outcomes; they do not establish a statistically reliable gain or a better portfolio decision. The models are compared on exactly the same decision dates, industries, execution dates, and exit dates.

## Date problems and how they were handled

1. **Five trading days differ from five calendar days.** The panel's source trading calendar defines each execution and exit date; the target is the compounded return from `t+2` through `t+6` after a next-close entry at `t+1`.
2. **Recent labels are not yet observable.** At a refit close, a five-day target is eligible only if its `exit_date` is at or before that refit date. Adjacent labels overlap, so filtering by decision date alone would leak future returns.
3. **Monthly refits must use the same calendar as the baseline.** Both methods refit on the first eligible validation decision date of each month and freeze the model for the rest of that month. Their saved prediction keys match exactly.
4. **The training window is five calendar years, not a fixed number of rows.** Holidays, leap years, and pending five-day labels make counts vary slightly. The helper safely maps February 29 to February 28 when shifting five years back.
5. **Boundary rows are purged.** The prepared panel omits labels crossing the training/validation and validation/test boundaries. The eligible validation dates are **2010-01-04 through 2014-12-22**; the late-December 2014 decisions that would exit in 2015 are not scored.
6. **Validation can learn from its own past, but not its future.** A later 2010–2014 refit may use earlier validation outcomes once completed. No 2015–2025 row enters a fit or metric. Standardization is recomputed using only eligible training rows at each refit.

## Verification and next step

Independent checks confirmed 12,520 unique prediction keys, an exact match to the baseline's dates and industries, 60 refits, completed-label counts at selected 2010/2012/2014 refits, ridge normal-equation residuals, sampled predictions, and pooled MAE/RMSE recomputed from the saved CSV. All checks passed.

Next, implement random forest and a small neural network under these same date and validation rules, with limited tuning. Freeze their choices before scoring 2015–2025. Forecast accuracy alone is not the project's final outcome; portfolio backtests will assess decision value.

Reproduce from the project root with `python3 src/ridge_validation.py`; only Python's standard library is needed.
