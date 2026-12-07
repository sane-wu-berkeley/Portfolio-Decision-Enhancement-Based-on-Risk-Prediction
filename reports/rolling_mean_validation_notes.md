# Rolling-mean baseline: validation run

## What was built

`src/rolling_mean_baseline.py` reads the frozen `data/processed/modeling_panel.csv` and writes:

- `data/processed/rolling_mean_validation_predictions.csv`: one prediction per industry and eligible validation decision date, with decision, execution, exit, and refit dates; training-window start; number of completed labels used; prediction; and actual five-day return.
- `reports/rolling_mean_validation_metrics.json`: overall and per-industry MAE, RMSE, signed mean error, and refit metadata.

This is the simple benchmark from the proposal. It does **not** use predictors, so it does not require feature standardization. It is not a ridge, random-forest, or neural-network result.

## Forecast rule

At the first eligible decision close in each calendar month from January 2010 through December 2014, calculate the average five-day target separately for each of the ten industries. Use decision dates in the prior **five calendar years**, excluding the refit date itself, and only rows with `exit_date <= refit_date`. Keep the ten means fixed for the rest of that month. The validation period advances chronologically: completed outcomes from earlier validation months may enter later refits. The 2015–2025 test rows are never eligible.

The first refit was on **2010-01-04** and used **1,252 completed labels per industry** from **2005-01-04** onward. The last refit was on **2014-12-01** and used **1,247** per industry from **2009-12-01** onward. Across the 60 monthly refits, the eligible count ranged from 1,246 to 1,252 per industry.

## Validation result

There are **1,252 eligible decision dates** and **12,520 industry forecasts**. For five-day returns, pooled MAE is **0.01814** (1.814 percentage points) and pooled RMSE is **0.02471** (2.471 percentage points). These 12,520 errors share dates and overlapping return windows; they are not independent observations. The JSON file contains each industry's metrics. These are forecasting errors, not portfolio performance or trading returns.

## Date issues and decisions

1. **A next-close trade cannot earn the entry day's return.** Features are known at decision close `t`; entry is close `t+1`. The five earned close-to-close returns are `t+2` through `t+6`, and exit is close `t+6`. The prepared target follows this timing, correcting the mismatch in the proposal's shorthand description of “next five-day” returns.
2. **Trading dates are irregular.** Weekends and market holidays mean “five-day” here means five subsequent trading returns, not five calendar days. The source's ordered trading dates define execution and exit dates.
3. **Outcomes are known only at exit.** Adjacent five-day labels overlap. For each monthly refit, the code filters on `exit_date <= refit_date`; a recent decision whose position has not exited cannot contribute its target. The forecast is formed at the refit close, so an outcome ending at that close is available.
4. **Boundary rows were purged in the prepared panel.** Decision dates whose five-day outcome crosses the 2009/2010 or 2014/2015 split boundary are absent from the modeling panel. Thus the validation forecast dates run from **2010-01-04** to **2014-12-22**, rather than every trading date through December 31. This is a conservative split rule; a few completed outcomes are permanently excluded near each boundary.
5. **The lookback is five calendar years.** The earliest allowed decision date is the monthly refit date shifted back five years, with February 29 clamped to February 28 when necessary. The number of labels therefore varies slightly by month and by pending outcomes.
6. **Monthly refits freeze predictions within the month.** A label completing mid-month is not incorporated until the next monthly refit. This follows the proposal's monthly refitting schedule.

## Checks performed

The script asserts that no unfinished or test-period target enters a refit. An independent recomputation checked selected refits in 2010, 2012, and 2014; verified every saved prediction against its panel row and date fields; and recomputed pooled MAE/RMSE from the saved CSV. All checks passed. No 2015–2025 outcomes were used or scored.

## Reproduce

From the project root, run `python3 src/rolling_mean_baseline.py`. The script needs only Python's standard library.
