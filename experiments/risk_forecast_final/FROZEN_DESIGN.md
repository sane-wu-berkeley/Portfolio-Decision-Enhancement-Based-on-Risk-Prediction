# Analysis design frozen before opening the 2026 outcomes

Frozen on December 3, 2026, before processing or scoring any 2026 returns.

## Forecasts

Use the pilot's exact causal features, targets, monthly five-calendar-year refits,
and hyperparameters for trailing five-day RMS, pooled Ridge, histogram gradient
boosting, and a 16-unit MLP. The primary forecast metric is pooled MAE of daily
five-day realized RMS volatility. Secondary metrics are RMSE and QLIKE. Select
Ridge as the main model on 2010--2014 validation MAE; keep the other three as
matched comparisons. No 2026-based model changes or tuning.

The later 2015--2025 period was already examined and is exploratory. Use 2026
through the last complete five-day label in the frozen September 2026 French
archive as a short, newly evaluated check. We will not assert that this is an
uncontaminated prospective test: data have been revised, and no live orders
were placed.

## Decisions

Retain the rolling five-year mean *return* forecast for every risk model.
Construct 500 joint return scenarios from completed five-day residual vectors,
standardized at their origin by trailing five-day RMS and scaled by current
risk predictions. Rebalance every five trading days. Same dates, industry set,
and starting wealth for all rules. Long only, weights sum to one. The primary
optimization comparison applies a 15% individual-weight cap to both nominal
CVaR and DRO, with 95% CVaR and 10 basis points per unit of L1 turnover.
Controls: equal weight, inverse-Ridge-risk, uncapped nominal Ridge, capped
nominal trailing-risk, capped nominal Ridge, and capped Ridge DRO.

Radius candidates: 0, 0.0001, 0.00025, 0.0005, and 0.001 in five-day return
units with Euclidean ground norm. Select the radius using 2012--2014 validation
net utility, mean five-day net return minus 0.5 times empirical 95% net-loss
CVaR. Break ties toward the smaller radius. The selection is itself exploratory
because earlier project analysis inspected that period. Compare selected-radius
DRO to *the same capped* zero-radius CVaR rule. Retain nominal uncapped as a
diagnostic, not the primary DRO comparator.

Report net terminal wealth, annualized excess Sharpe, empirical five-day net
loss CVaR, daily-close maximum drawdown, mean L1 turnover, and utility. Paired
moving-block bootstrap intervals use 12 consecutive decisions, 2,000 draws,
and seed 42. Uncertainty intervals describe sampling variation only and do
not repair repeated inspection or historical portfolio tradability.

Sensitivity: the fixed policy comparison at 0/5/10/25 bp costs and 90%/95%
CVaR. This is descriptive, not a new selection exercise. No 2026 outcome will
determine any policy parameter. Any later changes must be explicitly labeled
post-hoc.
