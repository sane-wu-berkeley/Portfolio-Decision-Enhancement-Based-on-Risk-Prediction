# Extension test design (written before extension outcomes)

The original pilot, final risk forecasts, and capped nominal/DRO runs remain unchanged.
The experiments below are separate, exploratory additions. The 2015--2025
period was previously inspected; 2026 is a short historical check, not a new
live trial. Neither is used to select an extension setting.

## LASSO

Fit pooled LASSO to log five-day RMS risk, with the same 11 causal predictors
and ten industry indicators used by Ridge. Exponentiate predictions before
scoring. Standardize on each training fold only. Select the L1 penalty from
{0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03} by mean original-scale MAE across
four expanding, date-grouped time-series folds within 2000--2009. A training
label enters a fold only if its exit date precedes the first validation date.
Then hold the penalty fixed for monthly trailing five-calendar-year refits.
The primary comparison to original Ridge is MAE; QLIKE is secondary. Record
nonzero features on the full initial training decade and their monthly
selection frequencies. Do not screen features using 2010 or later outcomes.

## PCA

At each date, form a vector of the ten industries' log trailing-20-day RMS
volatilities. Within each monthly completed-label training window, standardize
these date vectors, then fit PCA with 2 or 3 components. For the pooled Ridge
model, use those PC scores plus each industry's own 5/20/60-day log RMS,
5/20-day mean return, 20-day downside moment, VIX level/change, and industry
indicator. Thus PCA replaces the three cross-industry average-market RMS
features of the original Ridge, while retaining industry-specific information.
Use the original Ridge alpha=100. Select 2 or 3 components using 2010--2014
validation MAE. Record explained variance at every monthly refit. Refit PCA
and Ridge strictly within the trailing training window; no future date enters
the scaler or components.

## K-means group cap

Use four features per industry from the trailing 252 daily returns through
decision close: mean, RMS volatility, downside RMS, and beta to the equal-weight
ten-industry return. For K=3 and K=4, compute silhouette scores on the ten
industry feature vectors from 2000--2009 only. Choose the larger mean
silhouette (ties choose K=3). At each validation/test/2026 rebalance, form
features from the preceding 252 trading days, standardize across the ten
industries using current and prior information only, and fit K-means at that
date (random seed 42, 20 starts). The selected K is fixed.

The group cap is 40%, with the existing 15% single-industry cap. If an uneven
cluster assignment makes 40% infeasible, use the **smallest common group cap**
that satisfies sum_g min(cap, 0.15 * cluster_size_g) >= 1; record each such
relaxation. Apply identical group constraints to nominal CVaR and selected-
radius DRO (radius=0.00025 from the prior validation analysis), keeping the
same 500 scenarios, 95% CVaR, 10 bp L1 cost, dates, execution timing, and
Ridge risk forecasts. Compare both to the original 15%-capped nominal Ridge
and equal weights. Do not select K or group caps from portfolio outcomes.

Use paired 12-decision moving-block intervals for net-return and CVaR
differences. Report negative results plainly. All extension settings are
exploratory, including any 2010--2014 validation selection, because the
broader project has already inspected those periods.
