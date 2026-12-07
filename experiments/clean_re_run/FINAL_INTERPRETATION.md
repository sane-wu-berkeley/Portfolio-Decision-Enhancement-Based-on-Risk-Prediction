# Final interpretation of the clean rerun

## Prediction

Combined 2015-2026 MAE is **0.365% for LASSO**, **0.375% for Ridge**, and **0.471% for trailing-5d risk**. LASSO minus Ridge MAE is -0.010 percentage points [-0.034 percentage points, +0.004 percentage points]. The paired 95% interval includes zero, so the apparent LASSO advantage over Ridge is not robust by this check. Keep Ridge as the main policy input and LASSO as a robustness check.

## Portfolio decision

At 10 bp, Ridge risk forecasts have lower turnover than trailing risk (0.083 versus 0.414) and slightly lower observed CVaR (5.714% versus 5.813%). Nominal Ridge minus nominal trailing wealth is +0.816 [+0.223, +2.140], while their CVaR difference is -0.099 percentage points [-0.340 percentage points, +0.093 percentage points]; the wealth interval excludes zero but the CVaR interval does not. Among the four core policies (equal, nominal trailing, nominal Ridge, DRO Ridge), equal weights have the highest combined wealth (3.761); nominal Ridge reaches 3.685 and DRO Ridge 3.657. The paired intervals include zero for both nominal-minus-DRO wealth and CVaR; DRO Ridge therefore shows no robust advantage over nominal Ridge at the default 10 bp cost. At 5 bp, the paired wealth interval favors DRO Ridge; the direction changes across the 0/5/10/25 bp sensitivity grid, so this is a cost-specific exploratory finding rather than a stable DRO advantage. The exploratory PCA and variable-cap group policies have higher point-estimate wealth than equal weights, so the equal-weight claim applies only to the four core policies.

## Group cap

The group policy is an **exploratory variable-cap policy**. The requested 40% cap was relaxed in **410/590** decisions, and the maximum effective cap was **70%**. Relative to nominal Ridge, its CVaR difference is +0.440 percentage points [+0.224 percentage points, +0.742 percentage points], indicating higher tail loss under this bootstrap even though its wealth point estimate is higher. Its wealth interval is reported separately; these results do not show that a fixed 40% cap succeeds.

## Limits

The restricted-input boundary and monthly date audit support code-level time isolation. Some model settings came from earlier work that inspected later periods, so 2015-2026 remains exploratory in the broader study. Available 2026 data end September 30 and form a short check. Kenneth French industries are research portfolios, not executable securities; proportional costs are assumptions. Bootstrap intervals describe sampling uncertainty conditional on the already fitted policy paths; they do not repeat model selection or undo earlier test inspection. The 2026-only intervals are especially fragile because the short check spans about three 12-decision blocks.

See `final_tables.md` for every paired interval and `bootstrap_intervals.json` for exact values.
